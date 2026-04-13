import requests

LARK_APP_ID = "cli_a940bad015f85ed4"
LARK_APP_SECRET = "YVab9i6X11t2EYKujvhqpgUZCAjSg6SD"
LARK_APP_TOKEN = "TL5YbyfLda1MgasSm7JlXpmjgyb"

def get_tenant_token():
    resp = requests.post(
        "https://open.larksuite.com/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": LARK_APP_ID, "app_secret": LARK_APP_SECRET}
    )
    return resp.json().get("tenant_access_token")

def list_tables():
    token = get_tenant_token()
    if not token:
        print("Failed to get token")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(
        f"https://open.larksuite.com/open-apis/bitable/v1/apps/{LARK_APP_TOKEN}/tables",
        headers=headers
    )
    tables = resp.json().get("data", {}).get("items", [])
    print("Danh sách các bảng (Tables) trong Lark Base:")
    for t in tables:
        print(f" - Tên bảng: {t.get('name')}, Table ID: {t.get('table_id')}")

list_tables()
