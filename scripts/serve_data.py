#!/usr/bin/env python3
"""Local read-only JSON data service for the new Wetsverkenner."""
import itertools
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
from urllib.parse import parse_qs, unquote, urlsplit
from migration_store import Reader, safe, digest
from read_analysis import native_collection

DATA = Path(os.environ.get('WETSANALYSE_ROOT', '/data'))
LOCK = threading.Lock()
READERS = {}


def get_catalog(root):
    return json.loads((root / 'catalogus.json').read_bytes())


def query_records(root, stand, collection, offset, limit):
    c = get_catalog(root)
    entry = next((e for e in c['analyses'] if e['stand_id'] == stand), None)
    if entry is None:
        raise LookupError('Onbekende analysestand')
    path = safe(root, entry['path'])
    if digest(path.read_bytes()) != entry['sha256']:
        raise ValueError('Catalogushash wijkt af')
    manifest = json.loads(path.read_bytes())
    ap = path.parent / 'analyse.json'
    if digest(ap.read_bytes()) != manifest['files']['analyse.json']:
        raise ValueError('Analyse-inganghash wijkt af')
    a = json.loads(ap.read_bytes())
    if manifest['schema_version']=='3.0':
        native=native_collection(path.parent,manifest,collection)
        return {'stand_id':stand,'collection':collection,'offset':offset,'limit':limit,
                'total':len(native),'records':native[offset:offset+limit]}
    if collection in a['collections']:
        descriptors = [a['collections'][collection]]
    elif collection == 'concepts':
        descriptors = [r['collections']['concepts'] for r in a['concept_registers'] if 'concepts' in r['collections']]
    elif collection == 'registers':
        descriptors = [a['registers']]
    else:
        raise LookupError('Onbekende collectie')
    # One shared reader avoids reloading the global index for every page.
    # Serialise access to its bounded package cache.
    with LOCK:
        reader = READERS.setdefault(str(root), None)
        if reader is None:
            reader = READERS[str(root)] = Reader(root)
        rows = itertools.chain.from_iterable(reader.records(d) for d in descriptors)
        page = list(itertools.islice(rows, offset, offset + limit))
    return {'stand_id': stand, 'collection': collection, 'offset': offset,
            'limit': limit, 'total': sum(d['count'] for d in descriptors), 'records': page}


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, value):
        raw = json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        route = urlsplit(self.path)
        try:
            if route.path == '/health':
                c = get_catalog(DATA)
                return self.send_json(200, {'status': 'ok', 'analyses': len(c['analyses']),
                                            'readonly': True, 'frontend_available': False})
            if route.path == '/':
                return self.send_json(200, {'name': 'Wetsanalyse', 'service': 'JSON-gegevensinvoer voor Wetsverkenner',
                    'frontend_available': False, 'readonly': True,
                    'routes': ['/health', '/api/analyses', '/api/analyses/{stand_id}/{collection}?offset=0&limit=20']})
            if route.path == '/api/analyses':
                return self.send_json(200, get_catalog(DATA))
            parts = [unquote(x) for x in route.path.split('/') if x]
            if len(parts) == 4 and parts[:2] == ['api', 'analyses']:
                q = parse_qs(route.query)
                offset, limit = int(q.get('offset', ['0'])[0]), int(q.get('limit', ['20'])[0])
                if offset < 0 or not 1 <= limit <= 100:
                    raise ValueError('Gebruik offset >= 0 en limit tussen 1 en 100')
                return self.send_json(200, query_records(DATA, parts[2], parts[3], offset, limit))
            self.send_json(404, {'error': 'Onbekende route'})
        except LookupError as exc:
            self.send_json(404, {'error': str(exc)})
        except ValueError as exc:
            self.send_json(400, {'error': str(exc)})
        except (OSError, KeyError) as exc:
            self.log_error('Invoer niet beschikbaar: %s', type(exc).__name__)
            self.send_json(503, {'error': 'De geselecteerde JSON-invoer is niet beschikbaar.'})


if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', 8080), Handler).serve_forever()
