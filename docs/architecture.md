# Arquitetura

O Assistente de Delivery recebe pedidos por uma API REST e usa uma máquina de estados Standard para manter o processamento previsível, auditável e desacoplado da resposta síncrona da API.

## Responsabilidades dos serviços

| Serviço | Responsabilidade |
| --- | --- |
| Amazon API Gateway | Expõe `POST /orders` e `GET /orders/{orderId}`. |
| AWS Lambda | Executa responsabilidades pequenas: recepção, consulta, validação, pagamento simulado, personalização, atualização de status e tratamento de erro. |
| Amazon DynamoDB | Persiste o pedido, estado atual, valores, mensagens e todo o histórico de status. Usa cobrança sob demanda, criptografia e recuperação pontual. |
| AWS Step Functions Standard | Orquestra as decisões, esperas e encerramentos do pedido. Cada execução oferece histórico operacional completo. |
| Amazon Bedrock Runtime | Gera uma mensagem e resumo em português usando somente os dados mínimos do pedido. |
| Amazon CloudWatch Logs | Mantém logs das Lambdas e da máquina de estados, sem incluir dados de pagamento ou o conteúdo completo do pedido. |

## Por que Step Functions

O fluxo tem decisões de negócio, dois intervalos de espera e vários terminais possíveis. O Step Functions torna essas transições explícitas, aplica tentativas para falhas temporárias e permite acompanhar cada pedido no console sem deixar uma Lambda ativa durante as esperas. O workflow é Standard para preservar um histórico de execução mais completo e adequado ao processo de delivery.

## Por que Bedrock

O Bedrock permite trocar o modelo por parâmetro sem alterar o código. A Lambda usa a API Converse, envia apenas nome, preferências opcionais, itens, total e status, e exige JSON estruturado. A saída é validada antes de ser persistida. Qualquer indisponibilidade, resposta inválida ou erro de permissão usa uma mensagem padrão e não interrompe a entrega.

## Tratamento de falhas

As tarefas que podem ter falhas transitórias possuem `Retry` exponencial para erros do serviço Lambda. Os `Catch` encaminham falhas inesperadas para a Lambda de tratamento, que registra `PROCESSING_ERROR` e acrescenta esse evento ao histórico. Pedidos inválidos e pagamentos recusados são finais de negócio, não erros de infraestrutura, e encerram em `INVALID` e `PAYMENT_FAILED` respectivamente.

## Segurança

As credenciais são sempre obtidas pela cadeia padrão da AWS CLI ou pelo papel IAM da Lambda. Não existem chaves estáticas, cartões ou integração com gateway real. A função de personalização recebe permissão somente para invocar modelos Bedrock; as funções de dados recebem apenas as permissões DynamoDB que utilizam. A API e os logs não ativam rastreamento de corpo de requisição.
