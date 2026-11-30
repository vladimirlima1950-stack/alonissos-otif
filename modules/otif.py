import os
import base64
from datetime import datetime, date
import duckdb
import pandas as pd
import requests
import matplotlib.pyplot as plt
from io import BytesIO

# ============================================================
# Dicionário de Internacionalização (PT / EN)
# ============================================================

TEXTOS = {
    "PT": {
        "val_ped_nao_encontrado": "Arquivo de pedidos não encontrado.",
        "val_ped_erro_leitura": "Erro ao ler pedidos: {e}",
        "val_ped_colunas": "Arquivo de pedidos deve ter exatamente 5 colunas.",
        "val_ped_ok": "Arquivo de pedidos recebido e validado.",
        "val_fat_nao_encontrado": "Arquivo de faturamentos não encontrado.",
        "val_fat_erro_leitura": "Erro ao ler faturamentos: {e}",
        "val_fat_colunas": "Arquivo de faturamentos deve ter exatamente 5 colunas.",
        "val_fat_ok": "Arquivo de faturamentos recebido e validado.",
        "graf_titulo": "Nível de Serviço OTIF",
        "graf_xlabel": "Ano-Mês",
        "graf_ylabel": "Percentual (%)",
        "prefixo_arquivo": "OTIF_COMPLETO",
        "abas": {
            "grafico": "Grafico_OTIF",
            "ped_fatur": "Ped_Fatur",
            "nivel_servico": "Nivel_Servico",
            "backorder_det": "Backorder_Detalhes",
            "backorder_res": "Backorder_Resumo",
        },
        "colunas_ped_fatur": {
            "ordem": "ordem",
            "cliente_x": "cliente_pedido",
            "dta_desejada": "dta_desejada",
            "sku": "sku",
            "qde_pedida": "qde_pedida",
            "dta_desejada_amer": "dta_desejada_dt",
            "dta_efetiva": "dta_efetiva",
            "cliente_y": "cliente_faturamento",
            "qde_fatur": "qde_fatur",
            "numero_ordem": "numero_ordem",
            "dta_efetiva_amer": "dta_efetiva_dt",
            "max_data": "max_data",
            "tot_fatur": "tot_fatur",
            "pontua_data": "pontua_data",
            "pontua_qde": "pontua_qde",
            "pontua_total": "pontua_total",
            "ano": "ano",
            "mes": "mes",
        },
        "colunas_nivel_servico": {
            "ano": "ano",
            "mes": "mes",
            "total_linhas": "total_linhas",
            "linhas_atendidas": "linhas_atendidas",
            "nivel_servico_perct": "nivel_servico_perct",
            "ano_mes": "ano_mes",
        },
        "colunas_backorder_det": {
            "ordem": "ordem",
            "cliente_x": "cliente_pedido",
            "dta_desejada": "dta_desejada",
            "sku": "sku",
            "qde_pedida": "qde_pedida",
            "dta_desejada_amer": "dta_desejada_dt",
            "dta_efetiva": "dta_efetiva",
            "cliente_y": "cliente_faturamento",
            "qde_fatur": "qde_fatur",
            "numero_ordem": "numero_ordem",
            "dta_efetiva_amer": "dta_efetiva_dt",
            "max_data": "max_data",
            "tot_fatur": "tot_fatur",
            "pontua_data": "pontua_data",
            "pontua_qde": "pontua_qde",
            "pontua_total": "pontua_total",
            "ano": "ano",
            "mes": "mes",
            "dias_pendentes": "dias_pendentes",
        },
        "colunas_backorder_res": {
            "total_ordens": "total_ordens",
            "total_dias": "total_dias",
            "idade_backorder": "idade_backorder",
        },
        "email_subject": "Relatório Nível de Serviço aos Clientes - OTIF",
        "email_saudacao_padrao": "Cliente",
        "email_html": """
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            Olá, {primeiro_nome}!
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            O módulo <strong>Avaliação do Nível de Serviço</strong> foi processado com sucesso.
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            A planilha anexa permite avaliar o nível de atendimento aos clientes ao longo do período analisado.
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            A análise do nível de serviço mostra qual percentual da demanda foi atendido integralmente e permite identificar períodos de melhora ou deterioração do desempenho operacional.
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            O gráfico de evolução do nível de serviço facilita a identificação de tendências ao longo do tempo e ajuda a verificar se as ações adotadas pela empresa estão produzindo os resultados esperados.
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            O detalhamento dos back orders permite identificar os itens responsáveis pelos pedidos pendentes, auxiliando na priorização das compras, na redução das rupturas e na recuperação das vendas perdidas.
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            A análise da idade média dos back orders ajuda a medir há quanto tempo os clientes aguardam atendimento, indicando situações que podem comprometer a satisfação dos clientes e a fidelização.
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            <strong>Por onde começar?</strong>
            </p>
            
            <ol style='font-family: Arial; font-size: 15px; color: #333;'>
            <li>Verifique o nível de serviço médio do período e compare-o com a meta estabelecida pela empresa.</li>
            <li>Analise os meses com pior desempenho para identificar possíveis causas das rupturas.</li>
            <li>Identifique os itens que mais geraram back orders e avalie se os estoques de segurança são adequados.</li>
            <li>Priorize o atendimento dos back orders mais antigos para minimizar impactos no relacionamento com os clientes.</li>
            <li>Utilize os resultados deste módulo em conjunto com as análises de estoques, compras e fornecedores para identificar as principais causas das perdas de vendas.</li>
            <li>Acompanhe a evolução do nível de serviço ao longo do tempo para verificar se as ações corretivas estão produzindo resultados efetivos.</li>
            </ol>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            Atenciosamente,<br>
            MUPE Consultoria<br>
            Vladimir de Lima<br>
            WhatsApp: 19 99783-5054
            </p>
        """,
    },
    "EN": {
        "val_ped_nao_encontrado": "Orders file not found.",
        "val_ped_erro_leitura": "Error reading orders file: {e}",
        "val_ped_colunas": "Orders file must have exactly 5 columns.",
        "val_ped_ok": "Orders file received and validated.",
        "val_fat_nao_encontrado": "Invoices/Shipments file not found.",
        "val_fat_erro_leitura": "Error reading invoices/shipments file: {e}",
        "val_fat_colunas": "Invoices/Shipments file must have exactly 5 columns.",
        "val_fat_ok": "Invoices/Shipments file received and validated.",
        "graf_titulo": "OTIF Service Level (On-Time In-Full)",
        "graf_xlabel": "Year-Month",
        "graf_ylabel": "Service Level (%)",
        "prefixo_arquivo": "OTIF_REPORT",
        "abas": {
            "grafico": "OTIF_Chart",
            "ped_fatur": "Orders_Invoices",
            "nivel_servico": "Service_Level",
            "backorder_det": "Backorder_Details",
            "backorder_res": "Backorder_Summary",
        },
        "colunas_ped_fatur": {
            "ordem": "order_number",
            "cliente_x": "order_customer",
            "dta_desejada": "requested_date",
            "sku": "part_sku",
            "qde_pedida": "qty_ordered",
            "dta_desejada_amer": "requested_date_dt",
            "dta_efetiva": "ship_invoice_date",
            "cliente_y": "invoice_customer",
            "qde_fatur": "qty_shipped",
            "numero_ordem": "invoice_order_number",
            "dta_efetiva_amer": "ship_invoice_date_dt",
            "max_data": "final_ship_date",
            "tot_fatur": "total_qty_shipped",
            "pontua_data": "on_time_score",
            "pontua_qde": "in_full_score",
            "pontua_total": "otif_score",
            "ano": "year",
            "mes": "month",
        },
        "colunas_nivel_servico": {
            "ano": "year",
            "mes": "month",
            "total_linhas": "total_order_lines",
            "linhas_atendidas": "lines_fulfilled_otif",
            "nivel_servico_perct": "otif_service_level_pct",
            "ano_mes": "year_month",
        },
        "colunas_backorder_det": {
            "ordem": "order_number",
            "cliente_x": "order_customer",
            "dta_desejada": "requested_date",
            "sku": "part_sku",
            "qde_pedida": "qty_ordered",
            "dta_desejada_amer": "requested_date_dt",
            "dta_efetiva": "ship_invoice_date",
            "cliente_y": "invoice_customer",
            "qde_fatur": "qty_shipped",
            "numero_ordem": "invoice_order_number",
            "dta_efetiva_amer": "ship_invoice_date_dt",
            "max_data": "final_ship_date",
            "tot_fatur": "total_qty_shipped",
            "pontua_data": "on_time_score",
            "pontua_qde": "in_full_score",
            "pontua_total": "otif_score",
            "ano": "year",
            "mes": "month",
            "dias_pendentes": "days_past_due",
        },
        "colunas_backorder_res": {
            "total_ordens": "total_backordered_orders",
            "total_dias": "total_days_past_due",
            "idade_backorder": "avg_backorder_age_days",
        },
        "email_subject": "Customer Service Level Report - OTIF (On-Time In-Full)",
        "email_saudacao_padrao": "Valued Partner",
        "email_html": """
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            Hello {primeiro_nome},
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            Your <strong>Customer Service Level (OTIF)</strong> report has been processed and is attached to this email.
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            In parts distribution, your ability to deliver the right part on time and in full directly protects your margins and keeps accounts from turning to competitors. This workbook gives you a clear view of your order fulfillment performance across the analyzed period.
            </p>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            <strong>What is inside your report:</strong>
            </p>
            
            <ul style='font-family: Arial; font-size: 15px; color: #333;'>
            <li><strong>OTIF Trend Chart &amp; Service Level:</strong> Shows the exact percentage of order lines shipped complete and on schedule each month, helping you spot operational bottlenecks or confirm whether recent process changes are paying off.</li>
            <li><strong>Backorder Details:</strong> Pinpoints the exact SKUs and open customer orders causing short shipments so your purchasing team can prioritize replenishment, prevent stockouts, and recover at-risk revenue.</li>
            <li><strong>Backorder Summary (Average Age):</strong> Measures how many days customers have been waiting on open lines—an early warning indicator for customer churn and account dissatisfaction.</li>
            </ul>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            <strong>Where to start:</strong>
            </p>
            
            <ol style='font-family: Arial; font-size: 15px; color: #333;'>
            <li>Compare your average OTIF service level against your company target.</li>
            <li>Review the lowest-performing months to uncover root causes behind late or partial shipments.</li>
            <li>Identify top backordered SKUs and check whether your min/max levels and safety stock cover supplier lead times.</li>
            <li>Prioritize expediting the oldest open backorders first to protect key customer relationships.</li>
            <li>Cross-reference these findings with your inventory turnover and vendor lead-time data to stop recurring lost sales.</li>
            <li>Track your OTIF percentage month-over-month to verify that corrective actions are driving real results.</li>
            </ol>
            
            <p style='font-family: Arial; font-size: 15px; color: #333;'>
            Best regards,<br>
            MUPE Consulting<br>
            Vladimir de Lima<br>
            WhatsApp: +55 19 99783-5054
            </p>
        """,
    }
}


def normalizar_idioma(idioma: str) -> str:
    if not idioma:
        return "PT"
    lang = idioma.strip().upper()
    return "EN" if lang in ("EN", "EN-US", "ENGLISH", "INGLES", "INGLÊS") else "PT"


# ============================================================
# Função de LOG (console + arquivo)
# ============================================================

def log(msg):
    print(msg)

    log_path = os.path.join("uploads", "log.txt")
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception as e:
        print(f"Falha ao escrever log: {e}")


def ler_arquivo(caminho):
    if caminho.lower().endswith(".csv"):
        return duckdb.read_csv(
            caminho,
            header=True,
            sep=";",
            auto_detect=True,
            all_varchar=True
        ).df()

    elif caminho.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(
            caminho,
            dtype=str
        )

    raise ValueError(
        f"Formato não suportado: {caminho}"
    )


# ============================================================
# 1) Validação dos CSVs
# ============================================================

def validar_csv_pedidos(caminho_pedidos: str, idioma: str = "PT"):
    t = TEXTOS[normalizar_idioma(idioma)]

    if not os.path.exists(caminho_pedidos):
        return False, t["val_ped_nao_encontrado"]

    try:
        df = ler_arquivo(caminho_pedidos)
    except Exception as e:
        return False, t["val_ped_erro_leitura"].format(e=e)

    if df.shape[1] != 5:
        return False, t["val_ped_colunas"]

    return True, t["val_ped_ok"]


def validar_csv_faturamentos(caminho_faturamentos: str, idioma: str = "PT"):
    t = TEXTOS[normalizar_idioma(idioma)]

    if not os.path.exists(caminho_faturamentos):
        return False, t["val_fat_nao_encontrado"]

    try:
        df = ler_arquivo(caminho_faturamentos)
    except Exception as e:
        return False, t["val_fat_erro_leitura"].format(e=e)

    if df.shape[1] != 5:
        return False, t["val_fat_colunas"]

    return True, t["val_fat_ok"]


# ============================================================
# 2) Processamento OTIF
# ============================================================

def processar_otif(caminho_pedidos: str, caminho_faturamentos: str, idioma: str = "PT"):
    lang = normalizar_idioma(idioma)
    t = TEXTOS[lang]
    usar_dayfirst = (lang == "PT")
    EXPORTAR_PED_FATUR = False

    try:
        log("############################################################")
        log(f"# OTIF EXECUTADO EM {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | IDIOMA: {lang}")
        log("############################################################")

        log("Iniciando OTIF...")

        pedidos = ler_arquivo(caminho_pedidos)
        fatur = ler_arquivo(caminho_faturamentos)

        log(f"Pedidos lidos: {len(pedidos)} linhas")
        log(f"Faturamentos lidos: {len(fatur)} linhas")

        pedidos.columns = ["ordem", "cliente", "dta_desejada", "sku", "qde_pedida"]
        fatur.columns   = ["dta_efetiva", "cliente", "sku", "qde_fatur", "numero_ordem"]

        log("Convertendo quantidades...")

        pedidos["qde_pedida"] = pd.to_numeric(pedidos["qde_pedida"], errors="coerce").fillna(0)
        pedidos.loc[pedidos["qde_pedida"] < 0, "qde_pedida"] = 0

        fatur["qde_fatur"] = pd.to_numeric(fatur["qde_fatur"], errors="coerce").fillna(0)
        fatur.loc[fatur["qde_fatur"] < 0, "qde_fatur"] = 0

        log("Convertendo datas...")

        pedidos["dta_desejada_amer"] = pd.to_datetime(
            pedidos["dta_desejada"], errors="coerce", dayfirst=usar_dayfirst
        )

        ano_ref = date.today().year
        mes_ref = date.today().month - 2
        if mes_ref <= 0:
            mes_ref += 12
            ano_ref -= 1
        data_padrao = date(ano_ref, mes_ref, 1)

        fatur["dta_efetiva"] = fatur["dta_efetiva"].replace("", None)
        fatur["dta_efetiva_amer"] = pd.to_datetime(
            fatur["dta_efetiva"], errors="coerce", dayfirst=usar_dayfirst
        )
        fatur["dta_efetiva_amer"] = fatur["dta_efetiva_amer"].fillna(pd.Timestamp(data_padrao))

        log("Executando resumo de faturamento...")

        resumo = fatur.groupby(["numero_ordem", "sku"]).agg(
            max_data=("dta_efetiva_amer", "max"),
            tot_fatur=("qde_fatur", "sum")
        ).reset_index()

        log("Executando merge pedidos + faturamentos...")

        ped_fatur = pd.merge(
            pedidos,
            fatur,
            left_on=["ordem", "sku"],
            right_on=["numero_ordem", "sku"],
            how="left"
        )

        ped_fatur = pd.merge(
            ped_fatur,
            resumo,
            left_on=["ordem", "sku"],
            right_on=["numero_ordem", "sku"],
            how="left"
        )

        log(f"Linhas após merge: {len(ped_fatur)}")

        log("Calculando pontuações OTIF...")

        ped_fatur["max_data"] = ped_fatur["max_data"].fillna(pd.NaT)
        ped_fatur["tot_fatur"] = ped_fatur["tot_fatur"].fillna(0)

        ped_fatur["pontua_data"] = (
            ped_fatur["max_data"] <= ped_fatur["dta_desejada_amer"]
        ).astype(int)

        ped_fatur["pontua_qde"] = (
            ped_fatur["tot_fatur"] >= ped_fatur["qde_pedida"]
        ).astype(int)

        ped_fatur["pontua_total"] = (
            (ped_fatur["pontua_data"] + ped_fatur["pontua_qde"]) == 2
        ).astype(int)

        ped_fatur["ano"] = ped_fatur["dta_desejada_amer"].dt.year
        ped_fatur["mes"] = ped_fatur["dta_desejada_amer"].dt.month

        consol_fase2 = ped_fatur.groupby(["ano", "mes"]).agg(
            total_linhas=("sku", "count"),
            linhas_atendidas=("pontua_total", "sum")
        ).reset_index()

        consol_fase2["nivel_servico_perct"] = (
            consol_fase2["linhas_atendidas"] / consol_fase2["total_linhas"] * 1.0
        )

        log("Calculando backorder...")

        fase3 = ped_fatur[ped_fatur["tot_fatur"] < ped_fatur["qde_pedida"]].copy()
        fase3["dias_pendentes"] = (
            pd.Timestamp(date.today()) - fase3["dta_desejada_amer"]
        ).dt.days

        fase4 = pd.DataFrame({
            "total_ordens": [fase3["ordem"].nunique()],
            "total_dias": [fase3["dias_pendentes"].sum()]
        })
        fase4["idade_backorder"] = (
            fase4["total_dias"] / fase4["total_ordens"]
            if fase4["total_ordens"][0] > 0 else 0
        )

        # ============================================================
        # 3) Criar gráfico OTIF
        # ============================================================

       

        log("Gerando gráfico OTIF...")

        from matplotlib.ticker import PercentFormatter

        consol_fase2 = consol_fase2.sort_values(["ano", "mes"]).reset_index(drop=True)
        consol_fase2["ano_mes"] = (
            consol_fase2["ano"].astype(int).astype(str)
            + "-"
            + consol_fase2["mes"].astype(int).astype(str).str.zfill(2)
        )

        n_meses = len(consol_fase2)
        passo = 1 if n_meses <= 12 else 3

        fig, ax = plt.subplots(figsize=(12, 5.5))
        ax.plot(
            consol_fase2["ano_mes"],
            consol_fase2["nivel_servico_perct"],
            marker="o",
            linewidth=2,
            markersize=6,
            color="#2563eb"
        )

        ax.set_title(t["graf_titulo"], fontsize=13, fontweight="bold", pad=12)
        ax.set_ylabel(t["graf_ylabel"], fontsize=10)

        ax.set_ylim(0, 1.05)
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1.0, decimals=0))

        ax.set_xticks(range(0, n_meses, passo))
        ax.set_xticklabels(
            consol_fase2["ano_mes"].iloc[::passo],
            rotation=45,
            ha="right",
            fontsize=9
        )

        ax.grid(True, linestyle="--", alpha=0.5)
        plt.yticks(fontsize=9)

        img_data = BytesIO()
        plt.savefig(img_data, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        img_data.seek(0)
        
        
        
        
        # ============================================================
        # 4) Gerar Excel com gráfico na primeira aba (traduzido)
        # ============================================================

        log("Gerando Excel...")

        abas = t["abas"]
        col_pct_target = t["colunas_nivel_servico"]["nivel_servico_perct"].lower()
        col_idade_target = t["colunas_backorder_res"]["idade_backorder"].lower()

        # Colunas de data existentes antes da tradução dos cabeçalhos
        cols_data = [
            "dta_desejada",
            "dta_desejada_amer",
            "dta_efetiva",
            "dta_efetiva_amer",
            "max_data",
        ]

        # Copia as datas processadas para as colunas originais
        ped_fatur["dta_desejada"] = ped_fatur["dta_desejada_amer"]
        ped_fatur["dta_efetiva"] = ped_fatur["dta_efetiva_amer"]

        fase3["dta_desejada"] = fase3["dta_desejada_amer"]
        fase3["dta_efetiva"] = fase3["dta_efetiva_amer"]

        # Remove horas, minutos, segundos e microssegundos.
        # É importante executar isso ANTES de criar os DataFrames de exportação.
        for col in cols_data:
            if col in ped_fatur.columns:
                ped_fatur[col] = pd.to_datetime(
                    ped_fatur[col],
                    errors="coerce"
                ).dt.normalize()

            if col in fase3.columns:
                fase3[col] = pd.to_datetime(
                    fase3[col],
                    errors="coerce"
                ).dt.normalize()

        # Somente agora cria os DataFrames com os nomes traduzidos
        ped_fatur_export = ped_fatur.rename(
            columns=t["colunas_ped_fatur"]
        ).copy()

        consol_fase2_export = consol_fase2.rename(
            columns=t["colunas_nivel_servico"]
        ).copy()

        fase3_export = fase3.rename(
            columns=t["colunas_backorder_det"]
        ).copy()

        fase4_export = fase4.rename(
            columns=t["colunas_backorder_res"]
        ).copy()

        pasta_saida = os.path.dirname(caminho_pedidos)

        arquivo_xlsx = os.path.join(
            pasta_saida,
            f"{t['prefixo_arquivo']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )

        # Formato exibido no Excel
        formato_data_excel = "dd/mm/yyyy" if lang == "PT" else "yyyy-mm-dd"

        with pd.ExcelWriter(
            arquivo_xlsx,
            engine="xlsxwriter",
            date_format=formato_data_excel,
            datetime_format=formato_data_excel
        ) as writer:

            workbook = writer.book

            percent_fmt = workbook.add_format({
                "num_format": "0.00%"
            })

            num_fmt = workbook.add_format({
                "num_format": "0.00"
            })

            date_fmt = workbook.add_format({
                "num_format": formato_data_excel
            })

            # Nomes das colunas de data depois da tradução
            chaves_datas = [
                "dta_desejada",
                "dta_desejada_amer",
                "dta_efetiva",
                "dta_efetiva_amer",
                "max_data",
            ]

            nomes_colunas_datas_pf = {
                t["colunas_ped_fatur"][chave].lower()
                for chave in chaves_datas
            }

            nomes_colunas_datas_bd = {
                t["colunas_backorder_det"][chave].lower()
                for chave in chaves_datas
            }

            # Aba do gráfico
            worksheet_graf = workbook.add_worksheet(abas["grafico"])
            worksheet_graf.insert_image(
                "B2",
                "grafico.png",
                {"image_data": img_data}
            )

            # Aba Ped_Fatur / Orders_Invoices
            
            
            if EXPORTAR_PED_FATUR:

                ped_fatur_export.to_excel(
                    writer,
                    sheet_name=abas["ped_fatur"],
                    index=False
                )

                ws_pf = writer.sheets[abas["ped_fatur"]]

                for col_idx, col_name in enumerate(ped_fatur_export.columns):
                    if col_name.lower() in nomes_colunas_datas_pf:
                        ws_pf.set_column(
                            col_idx,
                            col_idx,
                            15,
                            date_fmt
                        )
                    
                    

            # Aba Nivel_Servico / Service_Level
            consol_fase2_export.to_excel(
                writer,
                sheet_name=abas["nivel_servico"],
                index=False
            )

            ws_ns = writer.sheets[abas["nivel_servico"]]

            for col_idx, col_name in enumerate(consol_fase2_export.columns):
                if col_name.lower() == col_pct_target:
                    ws_ns.set_column(
                        col_idx,
                        col_idx,
                        18,
                        percent_fmt
                    )

            # Aba Backorder_Detalhes / Backorder_Details
            fase3_export.to_excel(
                writer,
                sheet_name=abas["backorder_det"],
                index=False
            )

            ws_bd = writer.sheets[abas["backorder_det"]]

            for col_idx, col_name in enumerate(fase3_export.columns):
                if col_name.lower() in nomes_colunas_datas_bd:
                    ws_bd.set_column(
                        col_idx,
                        col_idx,
                        15,
                        date_fmt
                    )

            # Aba Backorder_Resumo / Backorder_Summary
            fase4_export.to_excel(
                writer,
                sheet_name=abas["backorder_res"],
                index=False
            )

            ws_br = writer.sheets[abas["backorder_res"]]

            for col_idx, col_name in enumerate(fase4_export.columns):
                if col_name.lower() == col_idade_target:
                    ws_br.set_column(
                        col_idx,
                        col_idx,
                        18,
                        num_fmt
                    )
                
        

        
            
        with pd.ExcelWriter(
            arquivo_xlsx,
            engine="xlsxwriter",
            datetime_format="dd/mm/yyyy",
            date_format="dd/mm/yyyy"
        ) as writer:
            
            workbook = writer.book
            
            

            percent_fmt = workbook.add_format({'num_format': '0.00%'})
            num_fmt = workbook.add_format({'num_format': '0.00'})
            # 1. Crie o formato de data (use 'dd/mm/yyyy' para PT se preferir formato brasileiro)
            date_fmt = workbook.add_format({'num_format': 'dd/mm/yyyy' if lang == 'PT' else 'yyyy-mm-dd'})

            # Lista das chaves originais das colunas que contêm datas
            chaves_datas = ["dta_desejada", "dta_desejada_amer", "dta_efetiva", "dta_efetiva_amer", "max_data"]
            nomes_colunas_datas = {t["colunas_ped_fatur"][k].lower() for k in chaves_datas}

            # Aba do gráfico
            worksheet_graf = workbook.add_worksheet(abas["grafico"])
            worksheet_graf.insert_image("B2", "grafico.png", {"image_data": img_data})

            # Aba Ped_Fatur

            if EXPORTAR_PED_FATUR:

                ped_fatur_export.to_excel(
                    writer,
                    sheet_name=abas["ped_fatur"],
                    index=False
                )

                ws_pf = writer.sheets[abas["ped_fatur"]]

                for col_idx, col_name in enumerate(ped_fatur_export.columns):
                    if col_name.lower() in nomes_colunas_datas_pf:
                        ws_pf.set_column(
                            col_idx,
                            col_idx,
                            15,
                            date_fmt
                        )



            # Aba Nivel_Servico
            consol_fase2_export.to_excel(writer, sheet_name=abas["nivel_servico"], index=False)
            ws_ns = writer.sheets[abas["nivel_servico"]]

            for col_idx, col_name in enumerate(consol_fase2_export.columns):
                if col_name.lower() == col_pct_target:
                    ws_ns.set_column(col_idx, col_idx, 18, percent_fmt)

            # Aba Backorder_Detalhes
            fase3_export.to_excel(writer, sheet_name=abas["backorder_det"], index=False)
            ws_bd = writer.sheets[abas["backorder_det"]]
            for col_idx, col_name in enumerate(fase3_export.columns):
                if col_name.lower() in nomes_colunas_datas:
                    ws_bd.set_column(col_idx, col_idx, 15, date_fmt)

            # Aba Backorder_Resumo
            fase4_export.to_excel(writer, sheet_name=abas["backorder_res"], index=False)
            ws_br = writer.sheets[abas["backorder_res"]]

            for col_idx, col_name in enumerate(fase4_export.columns):
                if col_name.lower() == col_idade_target:
                    ws_br.set_column(col_idx, col_idx, 18, num_fmt)

        log(f"Excel gerado: {arquivo_xlsx}")
        log("Processamento OTIF concluído.")

        return arquivo_xlsx

    except Exception as e:
        log(f"Erro interno: {e}")
        raise Exception(f"Falha ao processar OTIF: {e}")


# ============================================================
# 5) Envio de e-mail via RESEND
# ============================================================

def enviar_email_otif(
        arquivo_xlsx: str,
        email_destino: str,
        nome: str = "Cliente",
        idioma: str = "PT"
):
    lang = normalizar_idioma(idioma)
    t = TEXTOS[lang]

    log(f"Enviando e-mail OTIF ({lang}) para {email_destino} via Resend...")

    RESEND_API_KEY = os.getenv("RESEND_API_KEY")
    if not RESEND_API_KEY:
        log("ERRO: RESEND_API_KEY não configurada no Railway.")
        return False

    with open(arquivo_xlsx, "rb") as f:
        arquivo_bytes = f.read()

    arquivo_base64 = base64.b64encode(arquivo_bytes).decode("utf-8")

    if not nome or nome.strip().lower() in ("cliente", "client", "customer"):
        primeiro_nome = t["email_saudacao_padrao"]
    else:
        primeiro_nome = nome.strip().split()[0]

    html_corpo = t["email_html"].format(primeiro_nome=primeiro_nome)

    payload = {
        "from": "MUPE Consultoria <noreply@mupeconsult.com>",
        "to": email_destino,
        "subject": t["email_subject"],
        "html": html_corpo,
        "attachments": [
            {
                "filename": os.path.basename(arquivo_xlsx),
                "content": arquivo_base64,
                "type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            }
        ]
    }

    response = requests.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {RESEND_API_KEY}",
            "Content-Type": "application/json"
        },
        json=payload
    )

    if 200 <= response.status_code < 300:
        log("E-mail enviado com sucesso via Resend.")
        return True
    else:
        log(f"Erro ao enviar e-mail via Resend: {response.text}")
        return False