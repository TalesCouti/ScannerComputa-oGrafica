# Scanner de documentos

Aplicação em Python para detectar uma folha em uma foto, corrigir sua perspectiva e exportar um PNG. A interface aceita uma imagem do computador ou uma foto tirada pela câmera do navegador. Não usa VLM nem serviços pagos.

**Repositório:** https://github.com/TalesCouti/ScannerComputa-oGrafica

**Problema e público:** fotografias de folhas sobre mesas costumam ter perspectiva inclinada e fundo visível. A aplicação ajuda estudantes e pessoas que precisam guardar uma cópia legível de um documento. A entrada é uma foto; a saída esperada é a folha retificada em PNG.

## Instalação e execução

Recomendado: Python 3.11 ou superior. Na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

No navegador, selecione uma imagem ou permita o uso da câmera, ajuste os controles e clique em **Analisar imagem**. O projeto pode ser demonstrado offline com `examples/entrada_real.png` ou `examples/entrada_sintetica.png`. Caso a câmera não esteja disponível, use o upload. A apresentação principal é [`presentation/scanner_documentos.pptx`](presentation/scanner_documentos.pptx); o PDF na mesma pasta serve como cópia de consulta.

Para reconstruir a apresentação, instale `python -m pip install -r requirements-presentation.txt` e execute `python scripts/build_presentation.py` após gerar os exemplos e resultados. Esse pacote é necessário apenas para criar o PDF; a aplicação usa somente `requirements.txt`.

O arquivo PPTX pode ser aberto e editado diretamente no PowerPoint. O script `scripts/build_pptx.mjs` registra sua geração e usa `@oai/artifact-tool` do ambiente Codex; essa dependência não é necessária para executar o scanner nem para abrir o PPTX pronto.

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

## Arquitetura e estrutura

`app.py` recebe a imagem, expõe os controles e apresenta as saídas. `scanner.py` concentra validação, pré-processamento, detecção, transformação de perspectiva e cálculo das métricas. A interface chama a pipeline localmente; não há servidor externo ou modelo remoto.

| Caminho | Conteúdo |
| --- | --- |
| `app.py` | Interface Streamlit e tratamento de entradas/erros |
| `scanner.py` | Pipeline de visão computacional e métricas |
| `scripts/evaluate.py` | Geração de cenas sintéticas e avaliação reproduzível |
| `examples/` | Entrada, saída, referência de cantos e exemplo de falha, todos gerados pelo projeto |
| `results/` | Métricas por cena e análise dos testes |
| `presentation/` | Apresentação editável em PPTX e cópia em PDF |
| `scripts/build_pptx.mjs` | Fonte de geração da versão PowerPoint com textos editáveis |
| `requirements.txt` | Dependências da aplicação |
| `requirements-presentation.txt` | Dependência para reconstruir a apresentação |

Todos os caminhos usados pelo código são relativos à pasta do projeto; a interface processa imagens em memória. O script de avaliação usa a localização do próprio arquivo para encontrar a raiz.

## Exemplos e avaliação

- Foto real de entrada: [`examples/entrada_real.png`](examples/entrada_real.png).
- Saída da foto real: [`examples/resultado_real.png`](examples/resultado_real.png).
- Captura da interface: [`examples/interface_real.png`](examples/interface_real.png).
- Entrada sintética: [`examples/entrada_sintetica.png`](examples/entrada_sintetica.png).
- Saída sintética retificada: [`examples/resultado_sintetico.png`](examples/resultado_sintetico.png).
- Falha conhecida em baixo contraste: [`examples/falha_baixo_contraste.png`](examples/falha_baixo_contraste.png).
- Pontos reais do exemplo: [`examples/referencia.json`](examples/referencia.json).

A foto real e a captura de tela foram fornecidas pelo usuário e autorizadas explicitamente para este repositório público. A saída real foi gerada pela aplicação a partir dessa foto. As demais imagens são sintéticas, criadas pelo script do projeto. Para refazer os testes:

```powershell
python scripts/evaluate.py
```

O experimento fixo tem 10 cenas: cinco claras, três com sombra e duas de baixo contraste. As sementes são fixas. A taxa de detecção é o número de cenas com quadrilátero dividido pelo total. A IoU compara a área do quadrilátero detectado com a referência; o erro dos cantos é a média das distâncias em pixels dividida pela diagonal da imagem. O tempo mede apenas `detect_document`, sem upload, renderização ou download. Os resultados estão em [`results/metrics.json`](results/metrics.json) e [`results/relatorio.md`](results/relatorio.md). Valores de tempo variam conforme o computador; os exemplos sintéticos não representam uma avaliação ampla em fotos reais.

## Relação com Computação Gráfica

- Redimensionamento proporcional e mapeamento dos cantos da imagem reduzida para a original (`corners = selected / scale`).
- Transformação de perspectiva por matriz 3×3 e `warpPerspective`.
- Composição por camadas com máscara transparente sobre a foto.
- Desenho de contornos, pontos e números.
- Comparação entre original, mapa de bordas e documento corrigido.

## Limitações

A detecção pode falhar quando a folha tem pouco contraste com o fundo, as bordas estão encobertas, há sombras/reflexos fortes ou outros quadriláteros maiores aparecem na cena. A máscara HSV funciona melhor com papel branco/cinza sobre fundo com cor; ela pode selecionar uma superfície branca maior que a folha. A foto deve mostrar a folha inteira. O modo preto e branco pode perder detalhes de fotos e gráficos impressos.

## Evolução e contribuições

O primeiro detector usava apenas bordas Canny e falhou em uma foto real de folha com cantos curvos e sombra. O segundo estágio HSV foi acrescentado e a mesma foto passou a produzir uma saída retificada. A foto e a captura da interface foram posteriormente autorizadas pelo usuário para publicação neste repositório.

Integrantes informados pela equipe: Tales Coutinho Carlos, João Paulo Santos Botelho, Pedro Henrique Barbosa de Sousa, Luiz Fernando Mendes Nobre, Rafael Franklin Gomes Cruz e Gabriel Souto Carvalho. A divisão de atividades ainda será definida pela equipe. Os commits atuais são atribuídos a Tales Coutinho Carlos; os demais integrantes devem registrar suas próprias contribuições em commits identificáveis antes da entrega final. Não atribuí trabalho a ninguém sem confirmação.

## Fontes e créditos

- Código da aplicação, cenas sintéticas e apresentação: produção original deste projeto. Foto real e captura de tela: fornecidas pelo usuário, com autorização explícita para publicação. Nenhum código externo foi copiado ou adaptado. O PDF foi gerado com [ReportLab](https://www.reportlab.com/documentation/); o PPTX foi gerado com a ferramenta de apresentações do ambiente Codex.
- [OpenCV: contornos](https://docs.opencv.org/4.x/d4/d73/tutorial_py_contours_begin.html), [transformação de perspectiva](https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html) e [operações morfológicas](https://docs.opencv.org/4.x/d9/d61/tutorial_py_morphological_ops.html): documentação das técnicas utilizadas.
- [Streamlit: upload](https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader) e [entrada de câmera](https://docs.streamlit.io/develop/api-reference/widgets/st.camera_input): documentação da interface.
- [NumPy](https://numpy.org/doc/stable/) para operações numéricas. As bibliotecas e versões de execução estão em `requirements.txt` e na seção de instalação.
