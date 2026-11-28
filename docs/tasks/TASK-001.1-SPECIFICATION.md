
# TASK-001.1 — Bootstrap Hardening & CapCut Integration Validation

## 1. Identificação

- Project: AI Video Editor
- Task: TASK-001.1
- Type: Bug Fix / Technical Validation
- Priority: P0
- Previous task: TASK-001
- Repository: https://github.com/Lapidatto/capcut-ai-editor
- Reference branch: main

---

## 2. Contexto

A TASK-001 foi submetida a uma revisão estática
da implementação disponível no GitHub.

A arquitetura inicial foi aprovada.

Entretanto, foram identificadas pendências
funcionais, inconsistências documentais e
validações técnicas não realizadas.

Esta atividade deverá corrigir exclusivamente
essas pendências e concluir a investigação
da integração com CapCut.

Não reconstruir o projeto.

Não substituir componentes funcionais sem
justificativa técnica.

Preservar a arquitetura atualmente implementada.

O AI Video Editor continuará sendo um motor
genérico de automação de edição de vídeos.

A remoção de silêncios será apenas sua primeira
capacidade funcional.

---

## 3. Documentos de referência

Ler antes de iniciar:

- AGENTS.md
- README.md
- pyproject.toml
- docs/architecture.md
- docs/development.md
- docs/compatibility.md
- docs/tasks/TASK-001-REPORT.md
- docs/research/environment-inspection.md
- docs/research/capcut-integration-spike.md
- docs/adr/

Ler também, quando fornecidos:

- PROJECT_SPECIFICATION.md
- TASK-001-PROJECT-BOOTSTRAP.md

Não recriar documentos originais inventando
requisitos que não estejam disponíveis.

Caso os documentos originais sejam fornecidos,
armazená-los no repositório em local documentado.

Atualizar suas referências quando necessário.

---

## 4. Escopo

### Dentro do escopo

- Correção do comando doctor.
- Validação das ferramentas externas.
- Correção da infraestrutura de configuração.
- Integração de logging.
- Melhoria do tratamento de erros.
- Complementação dos testes.
- Configuração do FFmpeg e FFprobe.
- Revisão da documentação.
- Continuação do Technical Spike.
- Prova de conceito em projeto descartável.
- Validação de compatibilidade.

### Fora do escopo

- Motor de detecção de silêncios.
- CutPlanner de produção.
- TimelineTransformer de produção.
- CapCutAdapter de produção.
- Edição de projetos reais.
- Servidor MCP.
- Skills.
- Whisper.
- Silero VAD.
- Interface gráfica própria.
- Novas funcionalidades de edição.

Não iniciar a TASK-002 automaticamente.

---

## 5. Etapa 1 — Baseline da implementação

Antes de modificar o código:

1. Inspecionar o repositório local.
2. Registrar o estado atual dos arquivos.
3. Verificar a configuração do Git.
4. Preservar alterações locais do usuário.
5. Executar os testes existentes.
6. Executar Ruff.
7. Executar Mypy.
8. Executar doctor e doctor --json.
9. Registrar os resultados anteriores às correções.

Comandos de referência:

    uv sync --locked
    uv run pytest
    uv run ruff check .
    uv run ruff format --check .
    uv run mypy src
    uv run video-editor doctor
    uv run video-editor doctor --json

Não executar operações destrutivas no Git.

Não realizar commits ou push automaticamente
sem autorização do usuário.

---

## 6. BUG-001 — Completar o diagnóstico

Arquivo principal:

src/video_editor/application/doctor.py

### Problema

O comando doctor não contempla todas as
verificações solicitadas na TASK-001.

### Implementação requerida

Adicionar verificações de:

- Versão do CapCut, quando identificável.
- Disponibilidade do diretório dos projetos.
- Permissão real de leitura dos projetos.
- Diretório efetivo do workspace.
- Existência do workspace.
- Condições de criação do workspace.
- Espaço disponível em disco.
- Configuração efetiva.
- Estado conhecido de compatibilidade.
- Estado geral do ambiente.

Não realizar escritas em projetos CapCut
para testar permissões.

Quando o workspace ainda não existir,
verificar o diretório ancestral disponível.

### Estados individuais

Utilizar estados explícitos:

- PASSED
- WARNING
- FAILED
- NOT_DETECTED
- NOT_VERIFIED

### Estados de compatibilidade CapCut

- NOT_VERIFIED
- LIVE_SUPPORTED
- OFFLINE_ONLY
- UNSUPPORTED

### Estado geral

Apresentar estados distintos de prontidão para:

- Desenvolvimento.
- Análise de mídia.
- Inspeção de projetos.
- Edição de projetos.

Exemplo conceitual:

    development_ready: true
    media_analysis_ready: false
    project_inspection_ready: false
    project_editing_ready: false

Esses valores deverão ser calculados a partir
das verificações reais.

Não retornar valores estáticos que aparentem
representar validações realizadas.

A presença do executável CapCut não comprova
compatibilidade de integração.

### Modelos

Preferir modelos tipados para representar
o diagnóstico e seus resultados.

Evitar aumentar a utilização de dict[str, Any]
nas interfaces públicas.

Manter compatibilidade com os consumidores
existentes ou documentar mudanças no contrato.

### Critérios de aceitação

- [ ] Diagnóstico completo.
- [ ] Status individual por verificação.
- [ ] Estado geral calculado.
- [ ] Versão desconhecida reportada corretamente.
- [ ] Compatibilidade desconhecida reportada.
- [ ] Saída humana coerente com a saída JSON.
- [ ] Nenhuma alteração em projetos CapCut.

---

## 7. BUG-002 — Corrigir validação de executáveis

Arquivo:

src/video_editor/application/doctor.py

Função atual:

_tool_check()

### Problemas

- Disponibilidade determinada apenas pela
  existência do executável.
- Return code não verificado.
- Possibilidade de IndexError em saída vazia.
- Timeout não modifica adequadamente o estado.
- Erro de execução pode manter falso positivo.

### Implementação requerida

Diferenciar:

1. Executável não encontrado.
2. Executável encontrado.
3. Executável encontrado e executado.
4. Executável encontrado, mas inválido.
5. Execução interrompida por timeout.
6. Versão não identificada.

Validar:

- returncode
- stdout
- stderr
- timeout
- erros de permissão
- exceções de sistema operacional

Nunca acessar o primeiro elemento de uma
lista de linhas sem verificar sua existência.

Não utilizar shell=True.

Executar comandos com argumentos separados.

Manter timeout explícito.

### Testes obrigatórios

- [ ] Executável inexistente.
- [ ] Execução bem-sucedida.
- [ ] Return code diferente de zero.
- [ ] Stdout vazio.
- [ ] Stderr vazio.
- [ ] Timeout.
- [ ] PermissionError.
- [ ] OSError.
- [ ] Caminho contendo espaços.
- [ ] Caminho contendo caracteres Unicode.

---

## 8. BUG-003 — Integrar logging

Arquivos:

- src/video_editor/services/logging.py
- src/video_editor/cli/main.py

### Problema

A infraestrutura de logging existe, mas não
está integrada ao fluxo normal de execução.

### Implementação requerida

Configurar logging explicitamente no início
das operações relevantes.

Utilizar a configuração efetiva.

Registrar:

- operation_id.
- timestamp.
- nível.
- componente.
- comando.
- resultado.
- erros.

Garantir:

- Logs operacionais em stderr.
- Logs persistidos no workspace.
- UTF-8.
- Nenhum log operacional em JSON stdout.
- Nenhuma alteração de logging durante import.
- Tratamento de diretórios sem permissão.
- Ausência de handlers duplicados.

Não registrar conteúdo de áudio ou vídeo.

Não registrar credenciais.

Não registrar comandos com informações
sensíveis sem tratamento.

Quando não for possível criar o arquivo
de log, informar a limitação claramente
e preservar o diagnóstico somente leitura
quando isso for seguro.

### Critérios de aceitação

- [ ] Logging integrado.
- [ ] Arquivo de log gerado.
- [ ] Operation ID presente.
- [ ] Saída JSON permanece válida.
- [ ] Logs não alteram projetos CapCut.
- [ ] Erros de logging tratados.

---

## 9. BUG-004 — Fortalecer configurações

Arquivo:

src/video_editor/core/config.py

### Problema

Alguns campos críticos aceitam valores
genéricos sem validação suficiente.

### Implementação requerida

Utilizar tipos restritos quando apropriado.

Validar:

- execution_mode.
- logging.level.
- caminhos configurados.
- executáveis configurados.
- valores booleanos relevantes.
- estrutura das integrações.

Definir explicitamente os modos aceitos.

Exemplo:

- auto
- offline
- live

O modo solicitado não comprova capacidade.

Caso live seja solicitado, a integração
deverá possuir compatibilidade validada.

Caso contrário, bloquear a futura edição.

### Regras invioláveis

Não permitir que arquivos de configuração
autorizem:

- Escrita em formatos desconhecidos.
- Escrita direta em projetos abertos.
- Alteração de arquivos de mídia originais.
- Edição sem requisitos de segurança.

Revisar os campos existentes:

    allow_unknown_schema
    allow_direct_write_when_open

Remover esses campos se não houver necessidade
legítima ou restringir seus valores a false.

Não implementar mecanismos de escrita nesta task.

Validar também a configuração de processamento
local para que não exista envio externo implícito.

### Tratamento de erros

Tratar configurações:

- Inexistentes.
- Inválidas.
- Malformadas.
- Sem permissão de leitura.
- Com valores desconhecidos.
- Com seções incompatíveis.

Retornar mensagens claras.

### Critérios de aceitação

- [ ] execution_mode inválido rejeitado.
- [ ] logging.level inválido rejeitado.
- [ ] Configurações inseguras rejeitadas.
- [ ] TOML inválido tratado.
- [ ] Configuração inacessível tratada.
- [ ] Testes automatizados presentes.

---

## 10. BUG-005 — Precedência de configuração

Arquivos:

- src/video_editor/core/config.py
- src/video_editor/cli/main.py

### Implementação requerida

Permitir configuração personalizada através
de argumento explícito da CLI.

Exemplo:

    uv run video-editor doctor --config "config/custom.toml"

Implementar e documentar a precedência:

1. Argumentos explícitos da CLI.
2. Variáveis de ambiente.
3. Arquivo de configuração personalizado.
4. Arquivo de configuração padrão.

Realizar merge consistente entre configurações.

Não depender exclusivamente dos defaults
duplicados nos modelos Pydantic para
representar o merge entre arquivos TOML.

Garantir resolução previsível de caminhos.

Definir o comportamento de caminhos relativos.

Garantir funcionamento fora do diretório
raiz do projeto.

Manter o arquivo padrão empacotado na
distribuição Python.

### Testes obrigatórios

- [ ] Configuração padrão.
- [ ] Configuração personalizada parcial.
- [ ] Merge de configurações.
- [ ] Variáveis de ambiente sobrescrevem arquivo.
- [ ] Argumentos explícitos sobrescrevem ambiente.
- [ ] Execução fora da raiz do projeto.
- [ ] Arquivo personalizado inexistente.

---

## 11. BUG-006 — Melhorar cobertura comportamental

Arquivos existentes:

- tests/unit/test_doctor.py
- tests/unit/test_config.py
- tests/unit/test_cli.py

### Problema

O teste atual verifica a presença de
uma mensagem read-only, mas não demonstra
a preservação efetiva dos arquivos.

### Implementação requerida

Criar fixtures sintéticas representando
diretórios de projetos descartáveis.

Calcular hashes dos arquivos antes e depois
do comando doctor.

Verificar:

    before == after

Garantir que:

- Nenhum arquivo do projeto foi criado.
- Nenhum arquivo do projeto foi removido.
- Nenhum arquivo do projeto foi alterado.
- Nenhum processo do CapCut foi encerrado.

Utilizar mocks e monkeypatch nos testes
unitários para controlar:

- subprocess.run.
- shutil.which.
- psutil.process_iter.
- variáveis de ambiente.
- detecção de sistema operacional.
- permissões.
- caminhos.

Separar testes unitários de testes que
dependam do ambiente Windows real.

### Testes adicionais

Adicionar cenários para:

- FFmpeg ausente.
- FFprobe ausente.
- CapCut ausente.
- CapCut presente.
- CapCut em execução.
- CapCut com versão desconhecida.
- Diretório de projetos inexistente.
- Diretório sem permissão.
- Workspace inexistente.
- Espaço em disco insuficiente.
- Configuração inválida.
- Argumentos inválidos.
- Exit codes.
- Logging.
- Separação entre stdout e stderr.
- Contrato da saída JSON.

### Cobertura

Meta proposta para esta atividade:

- Cobertura geral de branches: >= 85%.
- Módulos críticos de configuração e
  segurança: >= 90%.

Não manipular exclusões para aumentar
artificialmente a cobertura.

A cobertura é complementar aos testes
comportamentais, não substitui esses testes.

---

## 12. BUG-007 — Consistência documental

Revisar:

- README.md
- AGENTS.md
- docs/architecture.md
- docs/compatibility.md
- docs/development.md
- docs/research/environment-inspection.md

Corrigir divergências entre:

- Status do bootstrap.
- Python do sistema e Python gerenciado.
- Estado das dependências.
- CapCut detectado versus validado.
- Funcionalidades disponíveis.
- Funcionalidades planejadas.

Atualizar o AGENTS.md para estabelecer:

A edição com CapCut aberto somente poderá
ocorrer através de uma integração comprovada
e segura.

A escrita direta em arquivos de projetos
abertos continua proibida.

Não declarar suporte live antecipadamente.

Preservar os princípios:

- Projeto único.
- Capacidades reutilizáveis.
- Skills independentes.
- Segurança validada pelo código.
- Processamento local.
- Implementação incremental.

Verificar se a especificação original e a
TASK-001 foram disponibilizadas pelo usuário.

Não inventar documentos ausentes.

Revisar o .gitignore para garantir que
projetos reais, backups, logs, mídia e
credenciais não sejam versionados.

Revisar documentação pública para evitar
exposição de informações locais desnecessárias.

---

## 13. Configurar FFmpeg e FFprobe

### Objetivo

Disponibilizar ferramentas funcionais
para futuras capacidades de mídia.

### Procedimento

1. Verificar disponibilidade no PATH.
2. Verificar caminhos configurados.
3. Verificar instalações conhecidas.
4. Caso ausentes, consultar métodos
   confiáveis de instalação no Windows.
5. Solicitar autorização necessária.
6. Instalar ou configurar os executáveis.
7. Validar funcionamento real.

Comando candidato:

    winget install --id Gyan.FFmpeg -e

Verificar a disponibilidade e a procedência
do pacote antes da instalação.

Não instalar software silenciosamente
contornando mecanismos de autorização.

Validar:

    ffmpeg -version
    ffprobe -version

Se necessário, configurar:

- FFMPEG_PATH
- FFPROBE_PATH

Não exigir alteração global do PATH
quando caminhos configuráveis forem suficientes.

### Validação adicional

Gerar uma mídia sintética simples em
workspace/experiments ou diretório temporário.

Inspecionar a mídia utilizando FFprobe.

Confirmar:

- Stream de vídeo.
- Stream de áudio.
- Duração.
- Frame rate.
- Codec.

Não implementar SilenceDetector nesta task.

### Critérios de aceitação

- [ ] FFmpeg executável.
- [ ] FFprobe executável.
- [ ] Versões registradas.
- [ ] Mídia sintética gerada.
- [ ] Metadados inspecionados.
- [ ] Doctor reflete o estado real.

---

## 14. Continuação do CapCut Technical Spike

### Objetivo

Comprovar a viabilidade da edição programática
de um projeto local existente.

### Pré-requisitos do usuário

- CapCut instalado.
- Versão real do editor identificada
  ou informada manualmente.
- Projeto descartável AI_EDITOR_TEST_001.
- Um único vídeo.
- Áudio incorporado.
- Velocidade 1x.
- Nenhum efeito.
- Nenhuma legenda.
- Nenhuma transição.
- CapCut fechado para estudo offline.

Se o usuário ainda não tiver criado o
projeto, solicitar exclusivamente essa
atividade manual.

Continuar outras correções independentes.

---

## 15. Investigar integração oficial

A pesquisa anterior não estabeleceu uma
integração oficial compatível.

Investigar especificamente:

https://www.capcut.com/tools/capcut-x-codex

Consultar documentação oficial atual.

Verificar:

- Disponibilidade da integração.
- Autenticação.
- Skills oficiais.
- Operações disponibilizadas.
- Suporte a projetos locais existentes.
- Suporte a edição de timeline.
- Suporte a projetos abertos.
- Persistência.
- Dependência de processamento em nuvem.
- Possibilidade de integração com Python.

Não confundir criação de um novo projeto
com edição de um projeto existente.

Não confundir automação em nuvem com
automação local do CapCut Desktop.

Registrar evidências e fontes.

Caso a integração oficial não atenda
ao escopo, documentar os motivos.

---

## 16. Investigar formato local

Localizar o projeto descartável.

Não assumir que o diretório padrão
é o diretório efetivamente utilizado.

Inspecionar somente leitura.

Identificar:

- ID do projeto.
- Nome do projeto.
- Arquivos de metadados.
- Arquivos de timeline.
- Materiais.
- Segmentos.
- Trilhas.
- Referências de mídia.
- Unidade temporal.
- Arquivos espelhados.
- Configurações relevantes.
- Formato legível ou desconhecido.

Registrar as descobertas.

Não compartilhar conteúdo pessoal
do projeto em documentação pública.

Não tentar contornar criptografia.

Se o formato não for compreendido,
bloquear qualquer escrita.

Avaliar alternativas comunitárias:

https://github.com/GuanYixuan/pyCapCut

https://github.com/mynrd/capcut_mcp

Verificar compatibilidade real antes
de incorporar dependências.

---

## 17. Experimento de corte

### Requisitos de segurança

- Utilizar exclusivamente projeto descartável.
- Criar backup verificável.
- Verificar hashes.
- Preservar mídia original.
- Não alterar projetos de produção.
- Não escrever com CapCut aberto.
- Não encerrar processos automaticamente.

### Procedimento

1. Registrar o estado inicial.
2. Identificar a timeline.
3. Criar backup experimental.
4. Comparar um corte manual no CapCut
   com o estado anterior do projeto.
5. Identificar os campos modificados.
6. Restaurar ou preparar o estado inicial.
7. Reproduzir um corte através de código
   ou integração suportada.

Exemplo conceitual:

    Original:
        0s - 15s

    Remove:
        5s - 8s

    Result:
        Segment 1:
            source: 0s - 5s
            target: 0s - 5s

        Segment 2:
            source: 8s - 15s
            target: 5s - 12s

    Final duration:
        12s

Escolher intervalos compatíveis com
a duração e resolução temporal reais.

### Validação

Verificar:

- Duração final.
- Continuidade da timeline.
- Referências dos materiais.
- Identificadores dos segmentos.
- Integridade da mídia original.
- Integridade do projeto.
- Capacidade de edição dos segmentos.

Não implementar uma solução de produção
durante o experimento.

---

## 18. Validação manual no CapCut

Caso o Codex não consiga controlar
a interface gráfica, solicitar a
participação do usuário.

Fornecer instruções objetivas:

1. Abrir o CapCut.
2. Abrir AI_EDITOR_TEST_001.
3. Verificar a quantidade de segmentos.
4. Verificar a duração final.
5. Reproduzir o vídeo.
6. Confirmar sincronização.
7. Confirmar que os segmentos são editáveis.
8. Salvar e fechar.
9. Reabrir o projeto.
10. Confirmar persistência.

Registrar evidências de cada etapa.

Estados permitidos:

- PASSED
- FAILED
- NOT_PERFORMED
- PENDING_MANUAL_VALIDATION

Não considerar validações pendentes
como aprovadas.

---

## 19. Validação da restauração

Após o experimento:

1. Fechar o CapCut normalmente.
2. Verificar o backup.
3. Restaurar o estado original.
4. Comparar os hashes relevantes.
5. Verificar a duração original.
6. Verificar referências de mídia.
7. Abrir novamente o projeto.
8. Confirmar a recuperação.

A restauração deverá ser restrita
ao projeto descartável.

Documentar falhas ou diferenças.

---

## 20. Investigar edição live

Somente após compreender o mecanismo
de integração utilizado.

Classificar:

- LIVE_SUPPORTED
- OFFLINE_ONLY
- NOT_VERIFIED
- UNSUPPORTED

Não tentar escrita direta em arquivos
de projetos abertos.

LIVE_SUPPORTED exige mecanismo seguro
de integração com o editor ativo.

Validar, quando aplicável:

- Alteração da timeline aberta.
- Autosave.
- Concorrência.
- Persistência.
- Salvamento.
- Reabertura.
- Recuperação.

Não tornar suporte live um requisito
obrigatório para avançar.

OFFLINE_ONLY é uma estratégia aceitável
para o MVP.

Documentar por versão e por adaptador.

---

## 21. Validação final

Executar:

    uv sync --locked
    uv run ruff check .
    uv run ruff format --check .
    uv run mypy src
    uv run pytest
    uv run pytest --cov=video_editor --cov-branch --cov-report=term-missing
    uv run video-editor version
    uv run video-editor doctor
    uv run video-editor doctor --json

Registrar resultados reais.

Não ignorar testes sem justificativa.

Não declarar cobertura ou aprovação
sem executar os comandos correspondentes.

---

## 22. Entregáveis

### Código

- Doctor atualizado.
- Diagnóstico tipado.
- Configuração validada.
- Logging integrado.
- Tratamento de erros corrigido.
- Testes complementares.

### Ambiente

- FFmpeg disponível.
- FFprobe disponível.
- CapCut identificado.
- Projeto descartável preparado.

### Documentação

- README atualizado.
- AGENTS.md atualizado.
- Compatibilidade atualizada.
- Relatório de ambiente atualizado.
- Pesquisa CapCut atualizada.
- ADR de integração atualizado conforme
  evidências reais.

### Prova de conceito

- Estrutura do projeto identificada.
- Corte programático reproduzível.
- Evidência de integridade.
- Evidência de abertura.
- Evidência de reprodução.
- Evidência de persistência.
- Evidência de restauração.

---

## 23. Relatório final

Criar:

docs/tasks/TASK-001.1-REPORT.md

Estrutura obrigatória:

1. Summary.
2. Initial baseline.
3. Audit findings.
4. Bugs corrected.
5. Files created.
6. Files modified.
7. Commands executed.
8. Tests added.
9. Test results.
10. Coverage.
11. Static analysis results.
12. FFmpeg and FFprobe status.
13. CapCut version.
14. CapCut integration research.
15. Proof of concept.
16. Manual validation results.
17. Backup and restoration evidence.
18. Compatibility classification.
19. Known limitations.
20. Blockers.
21. Recommended next task.
22. Final status.

Para cada bug, registrar:

- ID.
- Problema.
- Causa.
- Correção.
- Testes associados.
- Resultado.
- Evidências.

Não modificar retroativamente os resultados
históricos do relatório original.

Criar um novo relatório para esta atividade.

---

## 24. Definition of Done

### Bootstrap Hardening

- [ ] BUG-001 corrigido.
- [ ] BUG-002 corrigido.
- [ ] BUG-003 corrigido.
- [ ] BUG-004 corrigido.
- [ ] BUG-005 corrigido.
- [ ] BUG-006 corrigido.
- [ ] BUG-007 corrigido.
- [ ] Testes aprovados.
- [ ] Ruff aprovado.
- [ ] Mypy aprovado.
- [ ] Configuração reproduzível.
- [ ] Documentação atualizada.

### Ambiente

- [ ] FFmpeg validado.
- [ ] FFprobe validado.
- [ ] Versão do CapCut registrada.
- [ ] Projeto descartável disponível.

### Technical Spike

- [ ] Integração oficial investigada.
- [ ] Alternativas avaliadas.
- [ ] Formato do projeto inspecionado.
- [ ] Estratégia de integração identificada.
- [ ] Corte programático executado.
- [ ] Timeline validada.
- [ ] Mídia original preservada.
- [ ] Projeto aberto no CapCut.
- [ ] Reprodução validada.
- [ ] Salvamento validado.
- [ ] Reabertura validada.
- [ ] Restauração validada.
- [ ] Compatibilidade documentada.

### Finalização

- [ ] Relatório TASK-001.1 criado.
- [ ] Limitações documentadas.
- [ ] Bloqueios documentados.
- [ ] Próxima atividade recomendada.

A TASK-001.1 poderá ser parcialmente concluída
quando existir um bloqueio externo.

Nesse caso, separar os resultados de:

- Bootstrap.
- Ambiente.
- Technical Spike.
- Validações manuais.

Não declarar aprovação completa sem
as evidências correspondentes.

Não iniciar a TASK-002 automaticamente.

---

END OF TASK-001.1
