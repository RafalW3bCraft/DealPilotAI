"""Fixed-host bounded read-only wallet verification transport; no broadcast API."""
import json
from urllib.request import Request

from .runtime import PublicTestnetRPC,READS,_object,_nonfinite,_finite_float
from .verified_loop import LoopUnverified,_keccak
from .callback_evidence import _number,_hex

_L1_BLOCK='0x4200000000000000000000000000000000000015'
_FEE_GETTERS=frozenset(_keccak(signature)[:10] for signature in
    (b'operatorFeeScalar()',b'operatorFeeConstant()'))


class WalletReadRPC(PublicTestnetRPC):
    """Explicit extension for lookup/fee reads; original transport is unchanged."""
    def __init__(self,chain_id):
        super().__init__(chain_id)
        self.chain_id=chain_id

    @staticmethod
    def _height(value,latest=False):
        if latest and value=='latest':return
        _number(value)

    def _validate(self,method,params):
        if not isinstance(params,list) or method not in READS|{'eth_getTransactionByHash','eth_call','eth_getBalance','eth_getTransactionCount'}:
            raise ValueError('Read-only wallet method required')
        if method in {'eth_chainId','eth_blockNumber'}:
            if params:raise ValueError('Unexpected read parameters')
        elif method in {'eth_getTransactionByHash','eth_getTransactionReceipt'}:
            if len(params)!=1:raise ValueError('Exact transaction reference required')
            _hex(params[0],32)
        elif method=='eth_getBlockByNumber':
            if len(params)!=2 or params[1] is not False:raise ValueError('Bounded block header required')
            self._height(params[0])
        elif method=='eth_getCode':
            if len(params)!=2:raise ValueError('Exact code reference required')
            _hex(params[0],20);self._height(params[1],latest=True)
        elif method in {'eth_getBalance','eth_getTransactionCount'}:
            if len(params)!=2 or params[1] not in ({'latest','pending'} if method=='eth_getTransactionCount' else {'latest'}):
                raise ValueError('Bounded wallet preflight reference required')
            _hex(params[0],20)
        else:
            if (self.chain_id not in {84532,1301} or len(params)!=2 or not isinstance(params[0],dict)
                    or set(params[0])!={'to','data'} or params[0]['to'].lower()!=_L1_BLOCK
                    or params[0]['data'] not in _FEE_GETTERS):
                raise ValueError('Only documented operator fee getters permitted')
            self._height(params[1])

    def call(self,method,params):
        try:
            self._validate(method,params)
            request=Request(self.url,data=json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params)).encode(),
                headers={'Content-Type':'application/json','Accept':'application/json',
                         'User-Agent':'DealPilotAI/private-wallet-read-only'})
            with self.opener.open(request,timeout=5) as response:raw=response.read(1_048_577)
            if len(raw)>1_048_576:raise ValueError('response size')
            body=json.loads(raw.decode('utf-8'),object_pairs_hook=_object,
                            parse_constant=_nonfinite,parse_float=_finite_float)
            pending=[(body,1)]
            while pending:
                value,depth=pending.pop()
                if isinstance(value,(dict,list)):
                    if depth>32:raise ValueError('response depth')
                    pending.extend((child,depth+1) for child in
                        (value.values() if isinstance(value,dict) else value))
            if (not isinstance(body,dict) or body.get('jsonrpc')!='2.0' or type(body.get('id')) is not int
                    or body['id']!=1 or 'error' in body or 'result' not in body):
                raise ValueError('response envelope')
            return body['result']
        except Exception:
            raise LoopUnverified('Wallet read-only RPC unavailable or malformed') from None
