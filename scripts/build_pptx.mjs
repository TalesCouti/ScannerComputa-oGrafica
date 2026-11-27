// Editable PowerPoint version of the final presentation.
// Requires the Codex bundled @oai/artifact-tool runtime.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Presentation, PresentationFile } from '@oai/artifact-tool';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const build = path.join(root, 'tmp', 'pptx');
const metrics = JSON.parse(await fs.readFile(path.join(root, 'results', 'metrics.json'), 'utf8'));
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const C = { ink: '#172320', muted: '#53645d', green: '#18724d' };

function text(slide, value, x, y, w, h, size = 23, bold = false, color = C.ink,
              fontFamily = 'Arial') {
  const shape = slide.shapes.add({
    geometry: 'textbox',
    position: { left: x, top: y, width: w, height: h },
    fill: 'none',
    line: { style: 'solid', fill: 'none', width: 0 },
  });
  shape.text = value;
  shape.text.style = { fontFamily, fontSize: `${size}pt`, bold, color };
  return shape;
}

function start(title, section = 'TRABALHO FINAL') {
  const slide = deck.slides.add();
  slide.background.fill = '#ffffff';
  text(slide, section, 70, 44, 1050, 30, 13, true, C.green);
  text(slide, title, 70, 98, 1140, 95, 36, true);
  text(slide, 'Scanner de documentos | Computação Gráfica', 70, 671, 850, 24, 11, false, C.muted);
  text(slide, String(deck.slides.items.length).padStart(2, '0'), 1150, 671, 60, 24, 11, false, C.muted);
  return slide;
}

function bullets(slide, items, { y = 220, size = 23, gap = 68, width = 1120 } = {}) {
  items.forEach((item, index) => text(slide, `• ${item}`, 86, y + index * gap,
                                     width, gap - 3, size));
}

function code(slide, lines, y = 268, size = 19) {
  text(slide, lines.join('\n'), 102, y, 1080, 320, size, false, C.ink, 'Courier New');
}

async function picture(slide, filename, x, y, w, h, alt) {
  const bytes = await fs.readFile(path.join(root, 'examples', filename));
  const blob = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  slide.images.add({ blob, contentType: 'image/png', alt, fit: 'contain',
                     position: { left: x, top: y, width: w, height: h } });
}

let s;
s = start('Scanner de documentos', 'COMPUTAÇÃO GRÁFICA | PROJETO FINAL');
text(s, 'Visão computacional para localizar uma folha, corrigir a perspectiva e exportar uma cópia em PNG.',
     70, 245, 1080, 115, 26);
text(s, 'Python · OpenCV · Streamlit', 70, 440, 850, 45, 22, true, C.green);
text(s, 'Tales Coutinho Carlos · João Paulo Santos Botelho · Pedro Henrique Barbosa de Sousa · Luiz Fernando Mendes Nobre · Rafael Franklin Gomes Cruz · Gabriel Souto Carvalho',
     70, 555, 1100, 85, 16, false, C.muted);

s = start('Problema, entrada e saída');
text(s, 'Uma foto pode incluir mesa, inclinação e sombras. O objetivo é entregar a folha retificada para leitura ou arquivo.',
     70, 204, 1110, 70, 21);
await picture(s, 'entrada_sintetica.png', 85, 300, 500, 285, 'Documento sintético antes da correção');
await picture(s, 'resultado_sintetico.png', 690, 300, 500, 285, 'Documento sintético retificado');
text(s, 'ENTRADA SINTÉTICA', 85, 600, 440, 30, 16, true, C.green);
text(s, 'SAÍDA SINTÉTICA', 690, 600, 440, 30, 16, true, C.green);

s = start('Foto real: antes e depois');
text(s, 'Exemplo de correção de perspectiva em uma folha fotografada sobre uma mesa.',
     70, 205, 1100, 55, 21);
await picture(s, 'entrada_real.png', 100, 260, 460, 340, 'Foto real original');
await picture(s, 'resultado_real.png', 710, 260, 460, 340, 'Foto real retificada');
text(s, 'FOTO ORIGINAL', 100, 610, 440, 28, 16, true, C.green);
text(s, 'FOLHA RETIFICADA', 710, 610, 440, 28, 16, true, C.green);

s = start('Arquitetura da aplicação');
bullets(s, [
  'app.py recebe a imagem, expõe parâmetros e mostra os resultados.',
  'scanner.py valida, prepara, detecta, retifica e calcula as métricas.',
  'scripts/evaluate.py gera cenas com cantos conhecidos e mede a pipeline.',
  'O processamento é local; não há VLM ou serviço externo.',
], { size: 21, gap: 74 });
text(s, 'Entrada → validação → pré-processamento → contorno → homografia → PNG',
     90, 580, 1110, 40, 20, true, C.green);

s = start('Pipeline de visão computacional');
bullets(s, [
  'Aquisição e validação: arquivo ou câmera; limite de 20 MB e 24 MP.',
  'Preparação: redução proporcional até 1200 px no maior lado.',
  'Pré-processamento: cinza, Gaussiano, Canny e fechamento morfológico.',
  'Interpretação: quadrilátero convexo plausível representa a folha.',
  'Saída: homografia, sobreposição gráfica e download PNG.',
], { size: 21, gap: 76 });

s = start('Entrada e pré-processamento no código');
text(s, 'Os bytes do upload ou da câmera viram uma imagem BGR; uma versão menor facilita a detecção.',
     70, 207, 1100, 55, 21);
code(s, [
  'raw = np.frombuffer(data, dtype=np.uint8)',
  'image = cv2.imdecode(raw, cv2.IMREAD_COLOR)',
  'scale = min(1.0, max_side / max(height, width))',
  'gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)',
  'blurred = cv2.GaussianBlur(gray, (5, 5), 0)',
  'edges = cv2.Canny(blurred, edge_low,',
  '                  min(255, edge_low * 3))',
]);
text(s, 'O fechamento morfológico conecta trechos de borda antes da busca de contornos.',
     100, 606, 1080, 40, 18, true, C.green);

s = start('Detecção e estratégia complementar');
bullets(s, [
  'Canny destaca transições de intensidade; contornos viram polígonos.',
  'Se as bordas não fecham, HSV procura regiões de baixa saturação.',
  'Área mínima e convexidade reduzem pequenas detecções indevidas.',
  'Sem quadrilátero válido, a interface informa a ausência de detecção.',
], { size: 21, gap: 75 });
text(s, 'O VLM não foi usado: a pipeline visual faz a detecção.',
     90, 580, 1080, 40, 19, true, C.green);

s = start('Seleção do documento no código');
text(s, 'Os maiores contornos são aproximados; aceitamos quatro vértices e convexidade.',
     70, 205, 1100, 55, 21);
code(s, [
  'contours, _ = cv2.findContours(',
  '    edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)',
  'perimeter = cv2.arcLength(contour, True)',
  'polygon = cv2.approxPolyDP(',
  '    contour, fraction * perimeter, True)',
  'if len(polygon) == 4 and cv2.isContourConvex(polygon):',
  '    selected = order_corners(polygon)',
], 267, 18);
text(s, 'Alternativa HSV: saturação máxima 15, 20 e 30; fechamento e abertura morfológica.',
     100, 609, 1080, 40, 18, true, C.green);

s = start('Representação gráfica e coordenadas');
bullets(s, [
  'A imagem é reduzida sem alterar sua proporção.',
  'Os pontos retornam à original: p_original = p_reduzido / escala.',
  'Os cantos são ordenados: superior esquerdo, direito, inferior direito, esquerdo.',
  'Homografia 3×3 mapeia o quadrilátero para um retângulo.',
  'Máscara verde, contorno e pontos numerados aparecem sobre a foto.',
], { size: 20, gap: 76 });

s = start('Correção de perspectiva no código');
text(s, 'Após voltar às coordenadas originais, a matriz transforma a folha em um retângulo.',
     70, 205, 1110, 55, 21);
code(s, [
  'corners = selected / scale',
  'target = np.float32([[0, 0], [W-1, 0],',
  '                     [W-1, H-1], [0, H-1]])',
  'transform = cv2.getPerspectiveTransform(',
  '    corners.astype(np.float32), target)',
  'scanned = cv2.warpPerspective(image, transform, (W, H))',
  "png = cv2.imencode('.png', scanned)[1].tobytes()",
], 267, 17);
text(s, 'Trechos resumidos; W e H são as dimensões calculadas para a saída.',
     100, 608, 1080, 40, 18, true, C.green);

s = start('Interface e parâmetros');
bullets(s, [
  'Fonte: arquivo do computador ou câmera do navegador.',
  'Limiar Canny: controla a sensibilidade às bordas.',
  'Área mínima: ignora quadriláteros pequenos.',
  'Saída: colorida ou preto e branco; download PNG.',
  'Erros previstos: arquivo inválido, imagem grande e ausência de detecção.',
], { size: 21, gap: 76 });

s = start('Interface em execução');
text(s, 'A captura mostra tons de cinza, máscara por cor e contorno sobreposto à foto real.',
     70, 205, 1110, 55, 21);
await picture(s, 'interface_real.png', 105, 270, 1070, 340, 'Captura da interface com três etapas de processamento');

s = start('Métricas e protocolo de avaliação');
bullets(s, [
  'Taxa de detecção = cenas com folha encontrada / total.',
  'IoU = interseção / união dos polígonos detectado e anotado.',
  'Erro de canto = distância média dos vértices / diagonal da imagem.',
  'Desempenho = tempo de detect_document, sem upload ou interface.',
], { size: 21, gap: 76 });
text(s, '10 cenas sintéticas: 5 claras, 3 com sombra e 2 de baixo contraste.',
     90, 580, 1100, 40, 19, true, C.green);

s = start('Resultados e caso de falha');
const m = metrics.summary;
text(s, `${m.detected}/${m.sample_size} cenas detectadas | IoU média: ${m.mean_iou_detected.toFixed(3)} | Tempo médio: ${m.mean_latency_ms.toFixed(2)} ms`,
     70, 210, 1120, 55, 23, true, C.green);
await picture(s, 'falha_baixo_contraste.png', 90, 295, 450, 300, 'Cena sem detecção por baixo contraste');
text(s, 'As cenas 9 e 10 não foram detectadas. A IoU de 1,000 vale só para as oito detecções sintéticas; não mede fotos reais.',
     650, 315, 530, 200, 21);

s = start('Evolução e limites');
bullets(s, [
  'Versão inicial: apenas Canny; falhou na foto real com sombra e folha curva.',
  'Revisão: máscara HSV; a mesma foto passou a produzir uma saída.',
  'A máscara HSV recuperou o contorno na foto real com bordas pouco definidas.',
  'Limites: baixo contraste, reflexos, bordas encobertas e retângulos concorrentes.',
  'Próxima avaliação: mais fotos reais com cantos anotados manualmente.',
], { size: 20, gap: 76 });

s = start('Demonstração e equipe');
bullets(s, [
  'Execute streamlit run app.py e envie examples/entrada_real.png.',
  'Mostre contorno, etapas, PNG, controles e a falha de baixo contraste.',
  'Equipe: Tales, João Paulo, Pedro Henrique, Luiz Fernando, Rafael e Gabriel.',
  'Divisão de tarefas ainda a definir; commits atuais registram Tales.',
], { size: 20, gap: 78 });

s = start('Fontes e créditos');
bullets(s, [
  'Código, cenas sintéticas e apresentação: produção original.',
  'Foto real e captura da interface: acervo do projeto.',
  'OpenCV: docs.opencv.org/4.x — contornos, morfologia e perspectiva.',
  'Streamlit: docs.streamlit.io — upload, câmera e interface.',
  'NumPy: numpy.org/doc/stable — operações numéricas.',
  'github.com/TalesCouti/ScannerComputa-oGrafica',
], { size: 19, gap: 66 });

await fs.mkdir(build, { recursive: true });
for (const [index, slide] of deck.slides.items.entries()) {
  const blob = await deck.export({ slide, format: 'png', scale: 1 });
  await fs.writeFile(path.join(build, `slide-${String(index + 1).padStart(2, '0')}.png`),
                     new Uint8Array(await blob.arrayBuffer()));
}
const draft = path.join(build, 'scanner_documentos_draft.pptx');
await (await PresentationFile.exportPptx(deck)).save(draft);
console.log(`Draft: ${draft}; slides: ${deck.slides.items.length}`);
