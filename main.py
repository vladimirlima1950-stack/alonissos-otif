import sys
import os
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)
sys.path.append(os.path.join(BASE_DIR, "modules"))

from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse

from modules.otif import (
    processar_otif,
    validar_csv_pedidos,
    validar_csv_faturamentos,
    enviar_email_otif,
    log
)


def converter_para_utf8(caminho_arquivo):
    try:
        with open(caminho_arquivo, "rb") as f:
            conteudo = f.read()

        try:
            texto = conteudo.decode("utf-8")
        except UnicodeDecodeError:
            texto = conteudo.decode("latin-1")

        with open(caminho_arquivo, "w", encoding="utf-8") as f:
            f.write(texto)

        return True, "Arquivo convertido para UTF-8."

    except Exception as e:
        return False, f"Erro ao converter para UTF-8: {str(e)}"


app = FastAPI()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

pedidos_path = None
faturamentos_path = None


@app.get("/")
def home():
    return {"status": "online", "mensagem": "API OTIF funcionando"}


@app.post("/upload_pedidos")
async def upload_pedidos(file: UploadFile = File(...), idioma: str = "PT"):
    global pedidos_path

    try:
        pedidos_path = os.path.join(
            UPLOAD_DIR,
            file.filename
        )

        contents = await file.read()
        if len(contents) < 10:
            return JSONResponse(
                status_code=400,
                content={"status": "erro", "mensagem": "Arquivo de pedidos está vazio ou muito pequeno."}
            )

        with open(pedidos_path, "wb") as f:
            f.write(contents)

        if pedidos_path.lower().endswith(".csv"):
            ok_conv, msg_conv = converter_para_utf8(pedidos_path)
            if not ok_conv:
                return JSONResponse(
                    status_code=400,
                    content={"status": "erro", "mensagem": msg_conv}
                )

        ok, msg = validar_csv_pedidos(pedidos_path, idioma=idioma)
        if not ok:
            return JSONResponse(
                status_code=400,
                content={"status": "erro", "mensagem": msg}
            )

        return {"status": "ok", "arquivo": "pedidos.csv", "mensagem": msg}

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "erro", "mensagem": f"Falha ao receber pedidos: {str(e)}"}
        )


@app.post("/upload_faturamentos")
async def upload_faturamentos(file: UploadFile = File(...), idioma: str = "PT"):
    global faturamentos_path

    try:
        faturamentos_path = os.path.join(
            UPLOAD_DIR,
            file.filename
        )

        contents = await file.read()
        if len(contents) < 10:
            return JSONResponse(
                status_code=400,
                content={"status": "erro", "mensagem": "Arquivo de faturamentos está vazio ou muito pequeno."}
            )

        with open(faturamentos_path, "wb") as f:
            f.write(contents)

        if faturamentos_path.lower().endswith(".csv"):
            ok_conv, msg_conv = converter_para_utf8(faturamentos_path)
            if not ok_conv:
                return JSONResponse(
                    status_code=400,
                    content={"status": "erro", "mensagem": msg_conv}
                )

        ok, msg = validar_csv_faturamentos(faturamentos_path, idioma=idioma)
        if not ok:
            return JSONResponse(
                status_code=400,
                content={"status": "erro", "mensagem": msg}
            )

        return {"status": "ok", "arquivo": "faturamentos.csv", "mensagem": msg}

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "erro", "mensagem": f"Falha ao receber faturamentos: {str(e)}"}
        )


@app.get("/processar_otif")
def processar_otif_api(
    email: str,
    nome: str = "Cliente",
    idioma: str = "PT"
):
    global pedidos_path, faturamentos_path

    if not pedidos_path or not faturamentos_path:
        return JSONResponse(
            status_code=400,
            content={"status": "erro", "mensagem": "Envie pedidos e faturamentos antes de processar."}
        )

    idioma_limpo = (idioma or "PT").strip().upper()

    def tarefa():
        try:
            arquivo = processar_otif(pedidos_path, faturamentos_path, idioma=idioma_limpo)
            enviar_email_otif(
                arquivo,
                email,
                nome,
                idioma=idioma_limpo
            )
        except Exception as e:
            log(f"Erro no processamento em background: {e}")

    threading.Thread(target=tarefa).start()


    if idioma_limpo == "EN":
        mensagem = "Processing started. You will receive the report by email."
    else:
        mensagem = "Processamento iniciado. Você receberá o relatório por e-mail."

    return {
        "status": "ok",
        "mensagem": mensagem
    }