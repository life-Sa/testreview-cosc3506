import io
import json
import os
from pathlib import Path
import secrets
import threading
from flask import Flask,abort,redirect,render_template,request,session,url_for,Response
from fixtures.catalog import CATALOG
from .engine import evaluate,csv_report
from .storage import RunStore


ROOT=Path(__file__).resolve().parents[1]


def create_app(database=None):
    app=Flask(__name__)
    app.secret_key=secrets.token_hex(32)
    app.config.update(MAX_CONTENT_LENGTH=16384,SESSION_COOKIE_SAMESITE="Strict")
    store=RunStore(database or ROOT/"data"/"runs.sqlite")
    lock=threading.Lock()
    app.extensions["store"]=store

    @app.context_processor
    def context():
        if "csrf" not in session:session["csrf"]=secrets.token_hex(24)
        return {"csrf":session["csrf"]}

    @app.before_request
    def csrf_check():
        if request.method=="POST" and not secrets.compare_digest(session.get("csrf",""),request.form.get("csrf","!")):
            abort(400,"Invalid form token; reload the page")

    @app.after_request
    def security(response):
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Content-Security-Policy"]="default-src 'self'; style-src 'self'; script-src 'none'; frame-ancestors 'none'; form-action 'self'"
        response.headers["Cache-Control"]="no-store"
        return response

    @app.get('/')
    def index():return render_template('index.html',fixtures=CATALOG.values(),recent=store.recent())

    @app.post('/evaluate')
    def run():
        mode=request.form.get('mode','demo')
        if mode not in ('demo','full'):abort(400,'Unknown evaluation mode')
        if not lock.acquire(blocking=False):abort(409,'An evaluation is already running. Please wait.')
        try:
            report=evaluate(['shipping'] if mode=='demo' else None,repeats=1 if mode=='demo' else 5).to_dict()
            store.save(report)
        finally:lock.release()
        return redirect(url_for('report',rid=report['id']))

    @app.post('/load-evidence')
    def load_evidence():
        path=ROOT/'evidence'/'full-run.json'
        if not path.exists():abort(404,'Run the full CLI evaluation first')
        data=json.loads(path.read_text(encoding='utf-8'));store.save(data)
        return redirect(url_for('report',rid=data['id']))

    def get_report(rid):
        data=store.get(rid)
        if not data:abort(404)
        return data

    @app.get('/reports/<rid>')
    def report(rid):return render_template('report.html',data=get_report(rid),reviews=store.reviews(rid),standalone=False)

    @app.post('/reports/<rid>/review/<fid>')
    def review(rid,fid):
        data=get_report(rid)
        if fid not in [f['id'] for f in data['fixtures']]:abort(404)
        note=request.form.get('note','').strip()
        if len(note)>1500:abort(400,'Note too long')
        store.review(rid,fid,note);return redirect(url_for('report',rid=rid)+'#'+fid)

    @app.get('/reports/<rid>/export/<fmt>')
    def export(rid,fmt):
        data=get_report(rid)
        if fmt=='csv':body=csv_report(data);mime='text/csv'
        elif fmt=='json':body=json.dumps(data,indent=2);mime='application/json'
        elif fmt=='html':body=render_template('report.html',data=data,reviews=store.reviews(rid),standalone=True);mime='text/html'
        else:abort(404)
        return Response(body,mimetype=mime,headers={'Content-Disposition':f'attachment; filename=testreview-{rid}.{fmt}'})

    return app


if __name__=='__main__':
    create_app().run(host='127.0.0.1',port=int(os.environ.get('PORT','5050')),debug=False)
