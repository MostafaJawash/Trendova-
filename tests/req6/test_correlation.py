import json, uuid
import pytest
from req6_helpers import containers, get, logs
from tests.req3.live import Api
import time
pytestmark=pytest.mark.req6
def test_generated_and_supplied_correlation_ids():
    _,headers,_=get("http://nginx/health");generated=headers["X-Correlation-ID"];assert generated
    cid="req6-test-"+uuid.uuid4().hex
    import urllib.request
    with urllib.request.urlopen(urllib.request.Request("http://nginx/health",headers={"X-Correlation-ID":cid}),timeout=10) as response:assert response.headers["X-Correlation-ID"]==cid
    seen=[]
    for service in ("nginx","app"):
        if any(cid in logs(name) for name in containers(service)):seen.append(service)
    print("Correlation seen in",seen);assert seen==["nginx","app"] and generated!=cid

def test_one_order_keeps_id_across_grpc_outbox_and_worker():
    api=Api();admin=api.admin();_,user=api.new_user()
    # A just-restored gRPC channel can retain one failed transport attempt even
    # after the TCP probe is up. Retry only this disposable setup operation.
    deadline=time.time()+20;last=None
    while time.time()<deadline:
        try:
            product,_=api.new_product(admin,quantity=2);break
        except AssertionError as exc:
            last=exc;time.sleep(1)
    else: raise last
    cid="req6-order-"+uuid.uuid4().hex
    response=api.c.post('/orders',headers={**user,'X-Correlation-ID':cid},json={'items':[{'product_id':product,'quantity':1}]})
    assert response.status_code==201,response.text;assert response.headers['X-Correlation-ID']==cid
    deadline=time.time()+30;seen=set()
    while time.time()<deadline:
        for service in ('nginx','app','inventory-service','worker'):
            if any(cid in logs(name) for name in containers(service)):seen.add(service)
        if seen=={'nginx','app','inventory-service','worker'}:break
        time.sleep(1)
    print('Order',response.json()['id'],'correlation',cid,'services',sorted(seen))
    assert seen=={'nginx','app','inventory-service','worker'}
