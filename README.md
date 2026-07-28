# Assistente de Delivery com AWS Step Functions e Amazon Bedrock

Projeto em Python 3.12 para automatizar um pedido de delivery desde o recebimento até a entrega. A API recebe o pedido, persiste seus dados no DynamoDB e inicia um workflow Standard do AWS Step Functions. O workflow valida o pedido, simula o pagamento, cria uma comunicação personalizada com Amazon Bedrock e registra cada mudança de status.

## Objetivo

Demonstrar uma arquitetura serverless, segura e pronta para publicação no GitHub para o desafio de Assistente de Delivery com AWS Step Functions e Amazon Bedrock. Não há cobrança real nem armazenamento de cartão: o pagamento é uma simulação controlada pelo campo `simulatePaymentFailure`.

## Funcionalidades

- API REST para criar e consultar pedidos.
- Identificador UUID, datas UTC ISO 8601 e histórico imutável de status.
- Validação de cliente, itens, endereço, pagamento e limite de R$ 5.000,00.
- Pagamento simulado aprovado ou recusado.
- Mensagem e resumo personalizados em português via Amazon Bedrock Converse.
- Fallback local quando Bedrock não está disponível ou retorna JSON inválido.
- Esperas configuráveis para preparação e entrega.
- Retentativas para falhas temporárias e status `PROCESSING_ERROR` para falhas inesperadas.
- Testes unitários sem chamadas reais à AWS.

## Arquitetura

```mermaid
flowchart TD
    A[Cliente envia pedido] --> B[API Gateway]
    B --> C[Lambda Submit Order]
    C --> D[DynamoDB]
    C --> E[AWS Step Functions]
    E --> F[Validar pedido]
    F --> G{Pedido válido?}
    G -- Não --> H[Status INVALID]
    G -- Sim --> I[Processar pagamento]
    I --> J{Pagamento aprovado?}
    J -- Não --> K[Status PAYMENT_FAILED]
    J -- Sim --> L[Amazon Bedrock]
    L --> M[Mensagem personalizada]
    M --> N[Status PREPARING]
    N --> O[Status OUT_FOR_DELIVERY]
    O --> P[Status DELIVERED]
    P --> D
```

| Componente | Uso |
| --- | --- |
| API Gateway | Entrada HTTP e consulta de pedidos. |
| Lambda | Implementa as sete responsabilidades do domínio. |
| DynamoDB | Guarda pedido, mensagem, total e histórico. |
| Step Functions Standard | Orquestra decisões, tentativas e esperas. |
| Bedrock Runtime | Cria mensagem e resumo em JSON. |
| CloudWatch Logs | Observabilidade estruturada da aplicação. |

Consulte a documentação detalhada em [docs/architecture.md](docs/architecture.md).

## Estrutura de pastas

```text
.
├── template.yaml
├── src/
│   ├── shared/
│   ├── submit_order/
│   ├── get_order/
│   ├── validate_order/
│   ├── process_payment/
│   ├── personalize_order/
│   ├── update_order_status/
│   └── handle_processing_error/
├── tests/
├── events/
├── docs/
└── screenshots/
```

## Fluxo completo do pedido

1. `POST /orders` cria o UUID, salva `RECEIVED` e inicia o workflow.
2. O workflow registra `VALIDATING` e valida a estrutura e o valor do pedido.
3. Pedido inválido termina em `INVALID`; ele não chega ao pagamento.
4. Pedido válido registra `PAYMENT_PENDING` e simula o pagamento.
5. Um pagamento recusado termina em `PAYMENT_FAILED`.
6. Um pagamento aprovado registra `PAYMENT_APPROVED`, chama Bedrock e salva a resposta validada.
7. O pedido avança para `PREPARING`, espera o tempo configurado, segue para `OUT_FOR_DELIVERY`, espera novamente e finaliza em `DELIVERED`.

## Pré-requisitos

- Python 3.12.
- AWS CLI 2 configurado com uma identidade autorizada a criar os recursos.
- AWS SAM CLI instalado.
- Uma região com acesso a um modelo Amazon Bedrock habilitado para a conta.
- `make` em Linux, macOS ou Git Bash. Os comandos também podem ser executados manualmente.

### Configurar AWS CLI

Configure uma credencial pelo método padrão da AWS, sem copiar chaves para arquivos do projeto:

```bash
aws configure
aws sts get-caller-identity
```

Para organizações que usam IAM Identity Center, use `aws configure sso` e `aws sso login` no perfil escolhido. O SAM e o boto3 usarão a cadeia de credenciais configurada pela AWS CLI.

### Configurar Amazon Bedrock

No console do Amazon Bedrock, habilite o acesso a um modelo na mesma região usada no deploy. A disponibilidade de modelos, regiões e perfis de inferência varia por conta e região. Defina `BedrockModelId` com o identificador ou ARN aceito pelo modelo escolhido. O template o disponibiliza para a Lambda como `BEDROCK_MODEL_ID`; nenhum modelo é fixado no código.

Se o modelo exigir um perfil de inferência, informe o identificador/ARN compatível e ajuste a permissão `bedrock:InvokeModel` para o recurso permitido pela sua política organizacional. O fallback mantém o pedido em andamento se Bedrock não puder responder.

### Instalar AWS SAM CLI

Siga o instalador oficial do seu sistema operacional e valide a instalação:

```bash
sam --version
```

## Instalação e testes

```bash
make install
make test
```

Os testes utilizam mocks para a chamada Converse e não usam serviços AWS reais. A cobertura inclui pedido válido e inválido, cenários de pagamento, respostas Bedrock válidas e inválidas, exceção do Bedrock e serialização de `Decimal`.

## Build, validação e deploy

```bash
make build
make validate
make deploy
```

Durante `sam deploy --guided`, informe um valor para `BedrockModelId`, uma região que suporte o modelo e os tempos de espera. Um exemplo de configuração está em `samconfig.toml.example`; copie-o para `samconfig.toml` se quiser manter parâmetros locais. Para uma demonstração, os parâmetros `PreparationWaitSeconds` e `DeliveryWaitSeconds` já usam 10 segundos. Use `RetainOrdersOnDelete=true` em ambientes nos quais a tabela não pode ser removida ao apagar a stack.

## API

Após o deploy, obtenha `ApiUrl` nos outputs do CloudFormation e remova a barra final ao montar os comandos.

### Criar pedido aprovado

```bash
curl -X POST "$API_URL/orders" \
  -H "Content-Type: application/json" \
  -d '{
    "customer": {"name": "Willie", "preferences": "Prefere mensagens curtas e objetivas"},
    "items": [
      {"name": "Hambúrguer", "quantity": 2, "unitPrice": 25.9},
      {"name": "Refrigerante", "quantity": 1, "unitPrice": 8.0}
    ],
    "address": {"street": "Rua Exemplo", "number": "100", "city": "Ribeirão Preto", "state": "SP"},
    "paymentMethod": "pix",
    "simulatePaymentFailure": false
  }'
```

Resposta imediata esperada:

```json
{
  "orderId": "uuid-gerado",
  "status": "RECEIVED",
  "message": "Pedido recebido e enviado para processamento."
}
```

### Criar pedido com pagamento recusado

Envie o mesmo payload com `"simulatePaymentFailure": true`. A requisição é aceita, mas a execução encerra com `PAYMENT_FAILED` e não chama o Bedrock.

### Criar pedido inválido

```bash
curl -X POST "$API_URL/orders" \
  -H "Content-Type: application/json" \
  -d '{"customer":{"name":""},"items":[],"address":{},"paymentMethod":"boleto"}'
```

O pedido será salvo para auditoria e o workflow terminará em `INVALID` sem processar pagamento.

### Consultar pedido

```bash
curl "$API_URL/orders/SEU_ORDER_ID"
```

Depois das duas esperas de demonstração, a resposta contém `DELIVERED`, `total`, mensagem, resumo, datas e `statusHistory`. Veja uma referência em [docs/example-execution.json](docs/example-execution.json).

## Operação

### Step Functions

Abra o console do Step Functions, selecione a máquina `delivery-assistant-<ambiente>` e use a aba de execuções para visualizar o caminho e os dados de erro de cada pedido.

### CloudWatch Logs

No CloudWatch, consulte os grupos `/aws/lambda/...` das funções e `/aws/vendedlogs/states/delivery-assistant-<ambiente>` do workflow. Os logs são estruturados em JSON e registram IDs e eventos técnicos, sem corpo integral do pedido ou dados de pagamento.

### Remover recursos

```bash
aws cloudformation delete-stack --stack-name delivery-assistant-aws
aws cloudformation wait stack-delete-complete --stack-name delivery-assistant-aws
```

A tabela usa `DeletionPolicy: Delete` quando `RetainOrdersOnDelete=false`, opção adequada para demonstração. Com `RetainOrdersOnDelete=true`, ela usa `DeletionPolicy: Retain`. Em ambos os casos, `UpdateReplacePolicy: Retain` protege dados contra uma substituição acidental durante atualização do recurso.

## Custos e cuidados

O DynamoDB usa cobrança sob demanda. Step Functions Standard cobra por transição, Lambda por execução e duração, CloudWatch por ingestão/armazenamento de logs e Bedrock por uso do modelo. Limite testes, escolha tempos de espera pequenos e remova a stack ao finalizar. Verifique a página de preços atual da AWS antes de operar em produção.

## Segurança

- Não há Access Key, Secret Key ou dados de cartão no repositório.
- As credenciais são fornecidas pela AWS CLI localmente e por papéis IAM na AWS.
- O pagamento é somente uma simulação.
- As permissões são separadas por Lambda e limitadas às ações usadas.
- `BEDROCK_MODEL_ID` é uma variável de ambiente fornecida pelo parâmetro de deploy.
- O Bedrock recebe somente os dados necessários para mensagem e resumo.

## Principais aprendizados

O projeto mostra como separar lógica de domínio em Lambdas pequenas, preservar estado completo em uma máquina de estados, usar `ResultPath` para guardar resultados sem perder o pedido original e tratar IA generativa como integração opcional e validada.

## Possibilidades de melhoria

- Autenticação e autorização por Amazon Cognito.
- Idempotência para reenvios de requisição.
- Notificações por SMS, e-mail ou WhatsApp.
- Rastreamento do entregador e atualização em tempo real.
- Métricas, alarmes e dashboards operacionais.
- Índices para consultas por cliente ou período.

## Prints

Inclua capturas do API Gateway, execução do Step Functions, itens da tabela e logs em `screenshots/` ao publicar uma demonstração.

## Conclusão

O Assistente de Delivery combina API Gateway, Lambda, DynamoDB, Step Functions e Bedrock em um fluxo observável e resiliente. A aplicação pode ser implantada com SAM, testada localmente sem dependências externas e estendida para cenários reais de operação.
