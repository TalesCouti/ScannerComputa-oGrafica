# Scanner de documentos

Aplicação em Python para detectar uma folha em uma foto, corrigir sua perspectiva e exportar um PNG. A interface aceita uma imagem do computador ou uma foto tirada pela câmera do navegador. Não usa VLM nem serviços pagos.

## Instalação e execução

Recomendado: Python 3.11 ou superior. Na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Dependências principais declaradas em `requirements.txt`: Streamlit 1.50–1.x, OpenCV 4.10–5.x e NumPy 2.x. Ambiente verificado neste projeto: **Python 3.14.6, Streamlit 1.67.0, OpenCV headless 5.1.0.95 e NumPy 2.5.5**. Para registrar as versões exatas em outro computador, execute `python -m pip freeze` no ambiente instalado. Não há necessidade de instalar um modelo ou baixar pesos.

## Pipeline

1. **Aquisição:** upload JPG/PNG/WebP ou fotografia pela câmera do navegador.
2. **Validação:** decodificação, limite de 20 MB e 24 megapixels. Erros de arquivo e falta de câmera são exibidos na interface; o upload funciona sem câmera.
3. **Pré-processamento:** redimensionamento proporcional até 1200 px no maior lado; tons de cinza; suavização Gaussiana para reduzir ruído; Canny para bordas; fechamento morfológico para conectar bordas interrompidas.
4. **Visão computacional:** busca de contornos, aproximação de polígonos e seleção do maior quadrilátero convexo acima da área mínima. Quando as bordas da folha não formam um contorno fechado, uma máscara HSV de baixa saturação procura papel branco/cinza sobre um fundo colorido.
5. **Interpretação:** os quatro vértices representam os cantos da folha. Se não houver quadrilátero, a aplicação informa a ausência de detecção.
6. **Representação gráfica:** máscara verde transparente, contorno, cantos numerados e retificação por homografia.
7. **Interface:** original com detecção, bordas intermediárias, resultado corrigido e download PNG. Controles: limiar Canny, área mínima e modo colorido/preto e branco.
8. **Métricas:** tempo de processamento por imagem (ms). Com quatro cantos de referência anotados manualmente, a interface calcula a interseção sobre união (IoU) do polígono e o erro médio dos cantos como porcentagem da diagonal da imagem. Avalie várias fotos com fundos e ângulos diferentes e reporte média e casos de falha.

## Relação com Computação Gráfica

- Redimensionamento proporcional e mapeamento dos cantos da imagem reduzida para a original (`corners = selected / scale`).
- Transformação de perspectiva por matriz 3×3 e `warpPerspective`.
- Composição por camadas com máscara transparente sobre a foto.
- Desenho de contornos, pontos e números.
- Comparação entre original, mapa de bordas e documento corrigido.

## Limitações

A detecção pode falhar quando a folha tem pouco contraste com o fundo, as bordas estão encobertas, há sombras/reflexos fortes ou outros quadriláteros maiores aparecem na cena. A máscara HSV funciona melhor com papel branco/cinza sobre fundo com cor; ela pode selecionar uma superfície branca maior que a folha. A foto deve mostrar a folha inteira. O modo preto e branco pode perder detalhes de fotos e gráficos impressos.
