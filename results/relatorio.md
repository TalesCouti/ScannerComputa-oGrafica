# Resultados dos testes

## Método

Execute `python scripts/evaluate.py` para gerar dez cenas sintéticas determinísticas de 900 × 700 pixels. Cada cena contém um quadrilátero de referência. Cinco têm fundo colorido e boa iluminação; três têm sombra; duas têm papel e fundo cinza com pouco contraste. A avaliação usa os parâmetros padrão da aplicação: limiar Canny 55 e área mínima 15%.

O script grava as medições individuais em `metrics.json`. O tempo é medido dentro da pipeline `detect_document` em uma execução local no Windows com Python 3.14.6, OpenCV 5.1.0 e NumPy 2.5.5. É apenas uma medição de referência; não inclui inicialização do programa, câmera, envio, interface ou exportação.

## Resultados da execução registrada

| Métrica | Resultado |
| --- | ---: |
| Cenas avaliadas | 10 |
| Cenas com detecção | 8 |
| Taxa de detecção | 80% |
| IoU média entre as oito detecções | 1,000 |
| Erro médio dos cantos entre as oito detecções | 0,000% da diagonal |
| Tempo médio por cena | 12,04 ms |

As duas cenas de baixo contraste (9 e 10) ficaram **sem detecção**. A IoU e o erro dos cantos são médias **condicionadas às cenas detectadas**; os casos sem detecção não entram nessas duas médias. A IoU perfeita reflete as bordas geométricas simples das imagens sintéticas e não deve ser interpretada como desempenho esperado em fotografias reais.

## Teste qualitativo com foto real

Uma foto de folha sobre mesa fornecida pelo usuário falhou com a versão baseada apenas em Canny. Após incluir a máscara de baixa saturação em HSV, a mesma foto gerou uma folha retificada. Não há anotação manual dos quatro cantos dessa foto; portanto, não foi calculada IoU nem erro de canto para ela. O usuário autorizou a publicação da foto, da saída e da captura da interface em `examples/`.

## Limitações observadas e próximos testes

Baixo contraste impediu a detecção em 2/10 cenas sintéticas. Fotos reais com reflexos, oclusão ou vários retângulos podem gerar outros erros. Para uma avaliação mais representativa, a equipe deve obter permissão para publicar ou usar um conjunto de fotos reais, anotar manualmente seus quatro cantos e comparar os resultados por cenário.
