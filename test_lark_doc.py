import requests

LARK_APP_ID = "cli_a940bad015f85ed4"
LARK_APP_SECRET = "YVab9i6X11t2EYKujvhqpgUZCAjSg6SD"
LARK_DOC_APP_TOKEN = "PgnFbpum2aAVXmsaR65jwIQOphf"
LARK_DOC_TABLE_ID = "tblrsdfzJOZq4QR5"

def get_tenant_token():
    resp = requests.post(
        "https://open.larksuite.com/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": LARK_APP_ID, "app_secret": LARK_APP_SECRET}
    )
    return resp.json().get("tenant_access_token")

token = get_tenant_token()
if token:
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8"
    }
    resp = requests.get(
        f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_DOC_APP_TOKEN}/tables/{LARK_DOC_TABLE_ID}/records",
        headers=headers, 
        params={"page_size": 3}
    )
    data = resp.json()
    items = data.get("data", {}).get("items", [])
    for item in items:
        fields = item.get("fields", {})
        rec = item.get("record_id", "")
        ten = str(fields.get("Vị trí", fields.get("Tên tài liệu", ""))).strip()
        link = f"https://megakorea.larksuite.com/base/{LARK_DOC_APP_TOKEN}?table={LARK_DOC_TABLE_ID}&record_id={rec}"
        print(f"- {ten} | Link: {link}")
