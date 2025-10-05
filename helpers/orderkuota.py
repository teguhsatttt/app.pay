
import logging, httpx, json

class OrderKuotaProvider:
    def __init__(self, base_url, username, token, merchant=None,
                 create_path="/api/orkut/createpayment",
                 status_path="/api/orkut/cekstatus",
                 qr_send_field="qris", amount_as_string=True):
        self.base = base_url.rstrip("/")
        self.username = username
        self.token = token
        self.merchant = merchant
        self.create_path = create_path
        self.status_path = status_path
        self.qr_send_field = qr_send_field
        self.amount_as_string = amount_as_string
        self.http = httpx.Client(timeout=20)

    def _form(self, extra: dict):
        body = {"username": self.username, "token": self.token}
        if self.merchant: body["merchant"] = self.merchant
        body.update(extra)
        return body

    def create_payment(self, amount: int, qris_code: str, note=""):
        amt = str(int(amount)) if self.amount_as_string else int(amount)
        payload = { "amount": amt, self.qr_send_field: qris_code }
        if note: payload["note"] = note
        url = f"{self.base}{self.create_path}"
        try:
            r = self.http.post(url, data=self._form(payload),
                               headers={"Content-Type":"application/x-www-form-urlencoded"})
            r.raise_for_status()
        except httpx.HTTPStatusError as e:
            logging.error("CREATEPAYMENT %s %s\nURL:%s\nREQ:%s\nRESP:%s",
                          e.response.status_code, e.request.method, e.request.url,
                          json.dumps(payload, ensure_ascii=False), e.response.text[:1500])
            raise
        return r.json()

    def cek_status(self, key_value: str, key_param="keyorkut"):
        url = f"{self.base}{self.status_path}"
        payload = { key_param: key_value }
        try:
            r = self.http.post(url, data=self._form(payload),
                               headers={"Content-Type":"application/x-www-form-urlencoded"})
            r.raise_for_status()
        except httpx.HTTPStatusError as e:
            logging.error("CEKSTATUS %s %s\nURL:%s\nREQ:%s\nRESP:%s",
                          e.response.status_code, e.request.method, e.request.url,
                          json.dumps(payload, ensure_ascii=False), e.response.text[:1500])
            raise
        return r.json()

    @staticmethod
    def extract_key_and_qr(resp: dict):
        def dig(obj, path):
            cur = obj
            for p in path.split("."):
                if not isinstance(cur, dict) or p not in cur: return None
                cur = cur[p]
            return cur
        key = None
        for k in ("keyorkut","order_id","transactionId","data.key","data.keyorkut"):
            v = dig(resp, k) if "." in k else resp.get(k)
            if v: key = v; break
        qr = None
        for k in ("qrcode","qr","data.qrcode"):
            v = dig(resp, k) if "." in k else resp.get(k)
            if v: qr = v; break
        return key, qr

    @staticmethod
    def is_paid(resp: dict) -> bool:
        s = json.dumps(resp, ensure_ascii=False).lower()
        return any(x in s for x in ("paid",""status":"success"","success"))
