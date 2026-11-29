from testreview.app import create_app


def test_routes_exports_review_and_csrf(tmp_path):
    app=create_app(tmp_path/'test.sqlite');app.testing=True
    client=app.test_client();home=client.get('/')
    assert home.status_code==200 and b'Run shipping demo' in home.data
    assert client.post('/evaluate',data={'mode':'demo'}).status_code==400
    assert client.get('/reports/unknown').status_code==404
    data={'id':'unit','created_at':'test','fixtures':[],'summary':{},'environment':{},'configuration':{}}
    app.extensions['store'].save(data)
    assert client.get('/reports/unit/export/json').json['id']=='unit'
    assert client.get('/reports/unit/export/csv').status_code==200
    assert client.get('/reports/unit/export/bad').status_code==404
    with client.session_transaction() as session:token=session['csrf']
    assert client.post('/evaluate',data={'mode':'wrong','csrf':token}).status_code==400
    assert client.post('/reports/unit/review/not-in-report',data={'csrf':token,'note':'x'}).status_code==404


def test_notes_are_scoped_and_persisted(tmp_path):
    app=create_app(tmp_path/'test.sqlite');app.testing=True;store=app.extensions['store']
    store.save({'id':'r','created_at':'today','fixtures':[{'id':'shipping'}]})
    client=app.test_client();client.get('/')
    with client.session_transaction() as s:token=s['csrf']
    response=client.post('/reports/r/review/shipping',data={'csrf':token,'note':'Boundary reviewed against requirement'})
    assert response.status_code==302
    assert store.reviews('r')['shipping']=='Boundary reviewed against requirement'
