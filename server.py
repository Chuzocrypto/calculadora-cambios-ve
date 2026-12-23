import re
import httpx
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()

@app.get("/api/tasas")
async def obtener_tasas():
    bcv = None
    usdt = None
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    async with httpx.AsyncClient(timeout=6.0, headers=headers, verify=False) as client:
        # 1. Leer directamente la web oficial del BCV (toma el valor publicado para el siguiente dia habil)
        try:
            r_bcv = await client.get("https://www.bcv" + ".org.ve/")
            if r_bcv.status_code == 200:
                m = re.search(r'id="dolar".*?<strong>\s*([\d.,]+)\s*</strong>', r_bcv.text, re.S)
                if m:
                    valor_str = m.group(1).replace(".", "").replace(",", ".")
                    bcv = float(valor_str)
        except Exception:
            pass

        # 2. Respaldo DolarApi Venezuela
        if not bcv:
            try:
                r = await client.get("https://ve." + "dolarapi" + ".com/v1/dolares")
                if r.status_code == 200:
                    for item in r.json():
                        if item.get("fuente") == "oficial":
                            bcv = float(item.get("promedio"))
            except Exception:
                pass

        # Sumar 0.5% adicional al valor BCV
        if bcv:
            bcv = round(bcv * 1.005, 2)

        # 3. Binance P2P para USDT en tiempo real
        try:
            payload = {"fiat": "VES", "page": 1, "rows": 5, "tradeType": "BUY", "asset": "USDT"}
            r_p2p = await client.post("https://p2p." + "binance" + ".com/bapi/c2c/v2/friendly/c2c/adv/search", json=payload)
            if r_p2p.status_code == 200:
                anuncios = r_p2p.json().get("data", [])
                if anuncios:
                    precios = [float(a["adv"]["price"]) for a in anuncios]
                    usdt = round(sum(precios) / len(precios), 2)
        except Exception:
            pass

    return {"bcv": bcv, "usdt": usdt}

app.mount("/", StaticFiles(directory="public", html=True), name="public")
