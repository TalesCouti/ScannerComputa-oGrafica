"""Build the final PDF presentation from repository images and metrics."""

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
from reportlab.lib.utils import ImageReader


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "scanner_documentos.pdf"
DATA = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))
W, H = 960, 540
INK = colors.HexColor("#172320")
MUTED = colors.HexColor("#53645d")
GREEN = colors.HexColor("#18724d")
WHITE = colors.white

OUT.parent.mkdir(exist_ok=True)
pdf = canvas.Canvas(str(OUT), pagesize=(W, H))
pdf.setTitle("Scanner de documentos - Trabalho final de Computação Gráfica")
pdf.setAuthor("Equipe Scanner de Documentos")
page = 0


def paragraph(text: str, x: float, top: float, width: float,
              size: int = 18, leading: int | None = None, color=INK,
              bold: bool = False) -> float:
    style = ParagraphStyle("p", fontName="Helvetica-Bold" if bold else "Helvetica",
                           fontSize=size, leading=leading or size * 1.35,
                           textColor=color, spaceAfter=0)
    item = Paragraph(text, style)
    _, height = item.wrap(width, H)
    item.drawOn(pdf, x, top - height)
    return top - height


def image_fit(path: Path, x: float, y: float, width: float, height: float) -> None:
    img = ImageReader(str(path))
    iw, ih = img.getSize()
    ratio = min(width / iw, height / ih)
    draw_w, draw_h = iw * ratio, ih * ratio
    pdf.drawImage(img, x + (width - draw_w) / 2, y + (height - draw_h) / 2,
                  draw_w, draw_h, preserveAspectRatio=True, mask="auto")


def begin(title: str, section: str = "TRABALHO FINAL") -> None:
    global page
    page += 1
    pdf.setFillColor(WHITE)
    pdf.rect(0, 0, W, H, fill=1, stroke=0)
    paragraph(section, 55, 504, 840, 11, color=GREEN, bold=True)
    paragraph(title, 55, 467, 850, 34, 40, INK, True)
    pdf.setStrokeColor(colors.HexColor("#d6ded9"))
    pdf.line(55, 62, 905, 62)
    paragraph("Scanner de documentos  |  Computação Gráfica", 55, 48, 750, 10, color=MUTED)
    paragraph(f"{page:02d}", 868, 48, 35, 10, color=MUTED)


def finish() -> None:
    pdf.showPage()


def bullet_list(items: list[str], x=64, top=388, width=830, size=19, gap=13) -> None:
    for item in items:
        top = paragraph(f"<font color='#18724d'>•</font>  {item}", x, top, width, size)
        top -= gap


def code_lines(lines: list[str], x=76, top=310, size=17, line_gap=27) -> None:
    pdf.setFillColor(INK)
    pdf.setFont("Courier", size)
    for index, line in enumerate(lines):
        pdf.drawString(x, top - index * line_gap, line)


# 1 — Cover
begin("Scanner de documentos", "COMPUTAÇÃO GRÁFICA | PROJETO FINAL")
paragraph("Visão computacional para localizar uma folha, corrigir a perspectiva e exportar uma cópia em PNG.",
          55, 372, 760, 24, 34)
paragraph("Python · OpenCV · Streamlit", 55, 240, 720, 20, color=GREEN, bold=True)
paragraph("Equipe: Tales Coutinho Carlos, João Paulo Santos Botelho, Pedro Henrique Barbosa de Sousa, Luiz Fernando Mendes Nobre, Rafael Franklin Gomes Cruz e Gabriel Souto Carvalho.",
          55, 172, 840, 15, 23, MUTED)
finish()

# 2 — Problem, input, output, sources
begin("Problema, entrada e saída")
paragraph("Uma foto de folha pode incluir mesa, inclinação e sombras. O objetivo é entregar a folha retificada para leitura ou arquivo.",
          55, 395, 850, 18)
image_fit(ROOT / "examples" / "entrada_sintetica.png", 55, 110, 395, 225)
image_fit(ROOT / "examples" / "resultado_sintetico.png", 510, 110, 395, 225)
paragraph("ENTRADA SINTÉTICA", 55, 100, 390, 13, color=GREEN, bold=True)
paragraph("SAÍDA SINTÉTICA", 510, 100, 390, 13, color=GREEN, bold=True)
finish()

# 3 — Real photo, authorized by the user for the public repository
begin("Foto real: antes e depois")
paragraph("A foto enviada para depuração foi autorizada para esta apresentação e para o repositório público.",
          55, 394, 850, 18)
image_fit(ROOT / "examples" / "entrada_real.png", 55, 104, 395, 252)
image_fit(ROOT / "examples" / "resultado_real.png", 510, 104, 395, 252)
paragraph("FOTO ORIGINAL", 55, 93, 390, 13, color=GREEN, bold=True)
paragraph("FOLHA RETIFICADA", 510, 93, 390, 13, color=GREEN, bold=True)
finish()

# 4 — Architecture
begin("Arquitetura da aplicação")
bullet_list([
    "<b>app.py</b> recebe a imagem, expõe os parâmetros e mostra os resultados.",
    "<b>scanner.py</b> valida, prepara, detecta, retifica e calcula as métricas.",
    "<b>scripts/evaluate.py</b> cria cenas sintéticas com cantos conhecidos e mede a pipeline.",
    "Tudo é processado localmente; não há VLM, pesos de modelo ou serviço externo.",
], top=392)
paragraph("Entrada  →  validação  →  pré-processamento  →  contorno  →  homografia  →  PNG",
          64, 138, 820, 17, color=GREEN, bold=True)
finish()

# 5 — Pipeline and preprocessing
begin("Pipeline de visão computacional")
bullet_list([
    "<b>1. Aquisição e validação:</b> JPG, PNG, WebP ou câmera; limite de 20 MB e 24 MP.",
    "<b>2. Preparação:</b> redução proporcional até 1200 px no maior lado.",
    "<b>3. Pré-processamento:</b> tons de cinza, desfoque Gaussiano, Canny e fechamento morfológico.",
    "<b>4. Interpretação:</b> o maior quadrilátero convexo plausível representa a folha.",
    "<b>5. Saída:</b> transformação de perspectiva, sobreposição gráfica e download PNG.",
], top=394, size=18, gap=10)
finish()

# Technical detail — input and preprocessing
begin("Entrada e pré-processamento no código")
paragraph("Em app.py, o upload ou a câmera fornece bytes. scanner.py decodifica a imagem em BGR e prepara uma versão menor para detectar bordas.",
          55, 394, 850, 18)
code_lines([
    "raw = np.frombuffer(data, dtype=np.uint8)",
    "image = cv2.imdecode(raw, cv2.IMREAD_COLOR)",
    "scale = min(1.0, max_side / max(height, width))",
    "gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)",
    "blurred = cv2.GaussianBlur(gray, (5, 5), 0)",
    "edges = cv2.Canny(blurred, edge_low,",
    "                  min(255, edge_low * 3))",
])
paragraph("O fechamento morfológico conecta trechos de borda antes da busca de contornos.",
          76, 105, 815, 17, color=GREEN, bold=True)
finish()

# 6 — Method and failure handling
begin("Detecção e estratégia complementar")
bullet_list([
    "Canny destaca transições de intensidade; contornos são aproximados por polígonos.",
    "Se as bordas não fecham, uma máscara HSV procura regiões claras de baixa saturação.",
    "A área mínima e a convexidade reduzem pequenas detecções indevidas.",
    "Sem quadrilátero válido, a interface mostra uma mensagem e permite ajustar os controles.",
], top=391, size=18)
paragraph("VLM não foi usado: a detecção depende inteiramente da pipeline de visão computacional.",
          64, 140, 830, 17, color=GREEN, bold=True)
finish()

# Technical detail — contours and fallback
begin("Seleção do documento no código")
paragraph("O método ordena contornos por área, aproxima cada um por polígonos e aceita um quadrilátero convexo acima da área mínima.",
          55, 394, 850, 18)
code_lines([
    "contours, _ = cv2.findContours(",
    "    edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)",
    "perimeter = cv2.arcLength(contour, True)",
    "polygon = cv2.approxPolyDP(",
    "    contour, fraction * perimeter, True)",
    "if len(polygon) == 4 and cv2.isContourConvex(polygon):",
    "    selected = order_corners(polygon)",
], top=310, size=15, line_gap=26)
paragraph("Se não houver contorno fechado, HSV testa saturação máxima 15, 20 e 30; depois aplica fechamento e abertura morfológica.",
          76, 112, 810, 16, color=GREEN, bold=True)
finish()

# 7 — Graphics
begin("Representação gráfica e coordenadas")
bullet_list([
    "A imagem é redimensionada sem alterar sua proporção; os pontos voltam à original por <b>p_original = p_reduzido / escala</b>.",
    "Os quatro cantos são ordenados como superior esquerdo, superior direito, inferior direito e inferior esquerdo.",
    "Uma homografia 3 × 3 mapeia o quadrilátero para um retângulo.",
    "Máscara verde translúcida, contorno e pontos numerados são compostos sobre a foto.",
    "A interface compara tons de cinza, bordas ou máscara e resultado final.",
], top=394, size=18, gap=10)
finish()

# Technical detail — geometry and output
begin("Correção de perspectiva no código")
paragraph("A detecção ocorre na imagem reduzida. Os vértices retornam às coordenadas originais antes da transformação.",
          55, 394, 850, 18)
code_lines([
    "corners = selected / scale",
    "target = np.float32([[0, 0], [W-1, 0],",
    "                     [W-1, H-1], [0, H-1]])",
    "transform = cv2.getPerspectiveTransform(",
    "    corners.astype(np.float32), target)",
    "scanned = cv2.warpPerspective(image, transform, (W, H))",
    "png = cv2.imencode('.png', scanned)[1].tobytes()",
], top=310, size=16, line_gap=27)
paragraph("Trechos resumidos; W e H representam a largura e a altura calculadas para a saída.",
          76, 105, 815, 16, color=GREEN, bold=True)
finish()

# 8 — UI
begin("Interface e parâmetros")
bullet_list([
    "Fonte: arquivo do computador ou foto da câmera do navegador.",
    "Limiar Canny: altera a sensibilidade às bordas.",
    "Área mínima: ignora quadriláteros pequenos.",
    "Saída: colorida ou preto e branco; botão para baixar o PNG.",
    "Erros previstos: arquivo inválido, imagem grande, câmera indisponível e ausência de detecção.",
], top=390, size=19, gap=10)
finish()

# 9 — Actual interface screenshot
begin("Interface em execução")
paragraph("A captura enviada mostra tons de cinza, máscara por cor e o contorno sobreposto à foto real.",
          55, 395, 850, 18)
image_fit(ROOT / "examples" / "interface_real.png", 55, 82, 850, 278)
finish()

# 10 — Metrics
begin("Métricas e protocolo de avaliação")
bullet_list([
    "<b>Taxa de detecção:</b> cenas com folha encontrada / total de cenas.",
    "<b>IoU:</b> interseção / união entre o quadrilátero detectado e o anotado.",
    "<b>Erro de canto:</b> distância média dos quatro cantos, como % da diagonal da imagem.",
    "<b>Desempenho:</b> tempo de detect_document em milissegundos, sem interface ou upload.",
], top=390, size=18)
paragraph("Conjunto fixo: 10 cenas sintéticas (5 claras, 3 com sombra, 2 de baixo contraste).",
          64, 130, 830, 17, color=GREEN, bold=True)
finish()

# 11 — Results
begin("Resultados e caso de falha")
summary = DATA["summary"]
paragraph(f"{summary['detected']}/{summary['sample_size']} cenas detectadas  |  IoU média: {summary['mean_iou_detected']:.3f}  |  Tempo médio: {summary['mean_latency_ms']:.2f} ms",
          55, 393, 850, 20, color=GREEN, bold=True)
image_fit(ROOT / "examples" / "falha_baixo_contraste.png", 55, 104, 390, 248)
paragraph("As cenas 9 e 10 não foram detectadas: papel e fundo cinza têm pouco contraste. A IoU de 1,000 vale apenas para as oito detecções sintéticas; não mede fotos reais.",
          505, 348, 385, 18, 27)
finish()

# 12 — Evolution
begin("Evolução e limites")
bullet_list([
    "Versão inicial: apenas Canny; falhou em uma foto real com folha curva e sombra.",
    "Revisão: máscara HSV de baixa saturação; a mesma foto passou a produzir saída.",
    "A foto e a captura da interface foram publicadas com autorização do usuário.",
    "Limites atuais: baixo contraste, reflexos, bordas encobertas e retângulos concorrentes.",
    "Próxima avaliação: fotos reais autorizadas com cantos anotados manualmente.",
], top=390, size=18, gap=10)
finish()

# 13 — Demonstration and contributions
begin("Demonstração e equipe")
bullet_list([
    "Abra <b>streamlit run app.py</b> e envie <b>examples/entrada_real.png</b>.",
    "Mostre o contorno, as etapas, o PNG e os controles; teste também a falha de baixo contraste.",
    "Integrantes: Tales Coutinho Carlos, João Paulo Santos Botelho, Pedro Henrique Barbosa de Sousa, Luiz Fernando Mendes Nobre, Rafael Franklin Gomes Cruz e Gabriel Souto Carvalho.",
    "Divisão de tarefas entre integrantes: a definir pela equipe. O histórico atual registra os commits de Tales.",
], top=392, size=17, gap=12)
finish()

# 14 — Sources
begin("Fontes e créditos")
bullet_list([
    "Código, cenas sintéticas e apresentação: produção original; foto e captura: usuário, com autorização pública.",
    "OpenCV: docs.opencv.org/4.x — contornos, morfologia e transformação de perspectiva.",
    "Streamlit: docs.streamlit.io — upload, câmera e interface.",
    "NumPy: numpy.org/doc/stable — operações numéricas.",
    "Repositório: github.com/TalesCouti/ScannerComputa-oGrafica",
], top=390, size=18, gap=10)
finish()

pdf.save()
print(OUT)
