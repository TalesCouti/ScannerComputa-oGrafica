"""Streamlit interface for the document scanner."""

import hashlib

import cv2
import numpy as np
import streamlit as st

from scanner import decode_image, detect_document, encode_png, evaluate_corners


st.set_page_config(page_title="Scanner de documentos", page_icon="📄", layout="wide")
st.title("Scanner de documentos")
st.caption("Detecte uma folha em uma foto e corrija sua perspectiva.")

with st.sidebar:
    st.header("Entrada e parâmetros")
    source = st.radio("Fonte", ["Enviar imagem", "Tirar foto"], horizontal=True)
    edge_low = st.slider("Sensibilidade das bordas (limiar Canny)", 1, 200, 55)
    min_area = st.slider("Área mínima da folha (%)", 1, 80, 15)
    output_mode = st.selectbox("Saída", ["Colorida", "Preto e branco"])
    st.caption("Reduza o limiar para captar bordas fracas. Aumente a área mínima para ignorar objetos pequenos.")

input_file = (st.file_uploader("Selecione uma foto JPG, PNG ou WebP", type=["jpg", "jpeg", "png", "webp"])
              if source == "Enviar imagem" else st.camera_input("Fotografe uma folha"))

if input_file is None:
    st.info("Envie uma imagem ou fotografe uma folha para começar.")
    st.stop()

try:
    image = decode_image(input_file.getvalue())
except ValueError as exc:
    st.error(str(exc))
    st.stop()

image_key = hashlib.sha256(input_file.getvalue()).hexdigest()
if st.button("Analisar imagem", type="primary"):
    try:
        st.session_state["scan"] = detect_document(image, edge_low, min_area)
        st.session_state["scan_key"] = (image_key, edge_low, min_area)
    except (ValueError, cv2.error) as exc:
        st.error(f"Falha na análise: {exc}")
        st.stop()

key = (image_key, edge_low, min_area)
result = st.session_state.get("scan") if st.session_state.get("scan_key") == key else None
if result is None:
    st.info("Clique em **Analisar imagem** para processar a foto.")
    st.stop()

st.metric("Tempo de processamento", f"{result.elapsed_ms:.1f} ms")
if result.scanned is None:
    st.warning("Nenhuma folha foi detectada. Tente uma foto com fundo contrastante ou ajuste os parâmetros.")

left, right = st.columns(2)
with left:
    st.subheader("Original e detecção")
    st.image(cv2.cvtColor(result.overlay, cv2.COLOR_BGR2RGB), use_container_width=True)
with right:
    st.subheader("Documento corrigido")
    if result.scanned is not None:
        if output_mode == "Preto e branco":
            gray_scan = cv2.cvtColor(result.scanned, cv2.COLOR_BGR2GRAY)
            output = cv2.adaptiveThreshold(gray_scan, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                           cv2.THRESH_BINARY, 25, 12)
            st.image(output, use_container_width=True)
        else:
            output = result.scanned
            st.image(cv2.cvtColor(output, cv2.COLOR_BGR2RGB), use_container_width=True)
        st.download_button("Baixar PNG", encode_png(output), "documento_corrigido.png", "image/png")

with st.expander("Ver etapas de processamento"):
    a, b, c = st.columns(3)
    a.image(result.gray, caption="Tons de cinza", use_container_width=True)
    b.image(result.mask if result.mask is not None else result.edges,
            caption="Máscara por cor" if result.mask is not None else "Bordas após suavização e fechamento",
            use_container_width=True)
    c.image(cv2.cvtColor(result.overlay, cv2.COLOR_BGR2RGB), caption="Contorno sobreposto", use_container_width=True)

with st.expander("Avaliar qualidade com cantos de referência"):
    st.write("Informe os quatro cantos reais na imagem **original**, em pixels, na ordem superior esquerdo, superior direito, inferior direito, inferior esquerdo. A medida só é válida quando esses pontos forem anotados manualmente.")
    h, w = result.original.shape[:2]
    defaults = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    labels = ["Superior esquerdo", "Superior direito", "Inferior direito", "Inferior esquerdo"]
    reference = []
    for index, label in enumerate(labels):
        xcol, ycol = st.columns(2)
        x = xcol.number_input(f"{label} — X", 0, w - 1, int(defaults[index, 0]), key=f"x{index}_{image_key}")
        y = ycol.number_input(f"{label} — Y", 0, h - 1, int(defaults[index, 1]), key=f"y{index}_{image_key}")
        reference.append([x, y])
    if st.button("Calcular métricas de qualidade"):
        if result.corners is None:
            st.warning("Não há detecção para comparar com a referência.")
        else:
            try:
                iou, error = evaluate_corners(result.corners, np.array(reference), result.original.shape)
                st.metric("IoU da folha", f"{iou:.3f}")
                st.metric("Erro médio dos cantos", f"{error:.2f}% da diagonal")
            except (ValueError, cv2.error):
                st.error("Os pontos informados não formam um quadrilátero válido.")
