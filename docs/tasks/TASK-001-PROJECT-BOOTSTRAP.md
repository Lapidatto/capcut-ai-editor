
# TASK-001 — Project Bootstrap & CapCut Integration Research

## 1. Identificação da atividade

- Projeto: AI Video Editor
- Task ID: TASK-001
- Título: Project Bootstrap & CapCut Integration Research
- Tipo: Foundation / Technical Spike
- Prioridade: P0
- Plataforma inicial: Windows
- Linguagem principal: Python
- Interface inicial: CLI
- Editor inicial: CapCut Desktop
- Dependências de atividades anteriores: Nenhuma

---

## 2. Contexto do projeto

O AI Video Editor será um motor de automação de edição
de vídeos que disponibilizará capacidades técnicas para
agentes de inteligência artificial.

O projeto deverá possuir uma arquitetura modular,
extensível, reutilizável e independente de skills
específicas.

O sistema NÃO deverá ser desenvolvido como uma aplicação
exclusivamente destinada à remoção de silêncios.

A remoção de silêncios será apenas a primeira capacidade
funcional implementada no projeto.

Futuramente, o mesmo projeto poderá disponibilizar
capacidades como:

- Análise de áudio.
- Detecção de silêncios.
- Divisão de segmentos.
- Remoção de intervalos.
- Reorganização da timeline.
- Análise de fala.
- Remoção de erros de gravação.
- Remoção de repetições.
- Transcrição.
- Geração de legendas.
- Aplicação de efeitos.
- Aplicação de transições.
- Alteração de enquadramentos.
- Zoom.
- Edição visual.
- Manipulação de múltiplas trilhas.
- Exportação de vídeos.

Essas funcionalidades serão adicionadas progressivamente
ao mesmo projeto de software.

Não criar um projeto independente para cada
funcionalidade de edição.

---

## 3. Visão arquitetural de longo prazo

A arquitetura deverá considerar quatro responsabilidades
independentes.

### 3.1. Agente de inteligência artificial

Responsável por:

- Interpretar solicitações do usuário.
- Compreender o objetivo da edição.
- Selecionar as skills apropriadas.
- Selecionar capacidades disponíveis.
- Definir parâmetros de execução.
- Interpretar resultados.
- Coordenar operações.

### 3.2. Skills

Responsáveis por:

- Documentar procedimentos de edição.
- Definir estratégias de utilização das ferramentas.
- Orientar decisões específicas de cada atividade.
- Definir critérios de edição.
- Orientar a combinação de capacidades.
- Estabelecer parâmetros recomendados.
- Documentar condições e limitações.

Exemplos futuros de skills:

- silence-removal
- speech-editing
- captions-generation
- visual-editing
- social-media-editing

As skills deverão consumir capacidades disponibilizadas
pelo projeto principal.

Uma skill não deverá implementar novamente operações
técnicas que já existem no motor de edição.

A criação dessas skills não faz parte da TASK-001.

### 3.3. AI Video Editor

O projeto principal será responsável por:

- Disponibilizar ferramentas de análise.
- Disponibilizar operações de edição.
- Processar arquivos de mídia.
- Gerenciar projetos de edição.
- Manipular timelines.
- Validar parâmetros.
- Executar operações.
- Garantir segurança.
- Gerenciar backups.
- Gerenciar recuperação.
- Gerar resultados estruturados.

O projeto deverá funcionar independentemente de uma LLM.

As operações determinísticas deverão ser implementadas
diretamente em código.

Regras críticas de segurança deverão ser obrigatoriamente
validadas pelo código, independentemente das instruções
fornecidas por uma skill ou agente.

### 3.4. Integrações externas

Os adaptadores serão responsáveis por comunicar o motor
de edição com ferramentas externas.

O primeiro editor suportado será o CapCut Desktop.

A arquitetura não deverá impedir a criação futura de
adaptadores para outros editores.

Entretanto, não implementar integrações adicionais
nesta atividade.

---

## 4. Objetivo da TASK-001

Criar a fundação técnica do AI Video Editor.

Ao concluir esta atividade, o projeto deverá possuir:

1. Estrutura inicial de diretórios.
2. Ambiente Python reproduzível.
3. Gerenciamento de dependências.
4. Configuração de qualidade de código.
5. Infraestrutura inicial de testes.
6. CLI inicial.
7. Configuração centralizada.
8. Logging inicial.
9. Tratamento inicial de erros.
10. Documentação técnica.
11. Instruções permanentes para o Codex.
12. Diagnóstico do ambiente local.
13. Investigação da integração com o CapCut.
14. Documentação das capacidades identificadas.
15. Prova de conceito de integração, quando viável.

O objetivo não é entregar o motor completo de edição.

O objetivo é estabelecer uma base confiável para
implementação incremental das próximas capacidades.

---

## 5. Documentação de referência

Antes de realizar alterações:

1. Localizar PROJECT_SPECIFICATION.md.
2. Ler integralmente sua especificação.
3. Identificar requisitos técnicos relevantes.
4. Identificar regras de segurança.
5. Identificar decisões arquiteturais.
6. Identificar limitações conhecidas.
7. Verificar se existe um AGENTS.md.
8. Inspecionar arquivos existentes no repositório.

A especificação anterior descreve detalhadamente a
primeira funcionalidade de remoção de silêncios.

Interpretar seus requisitos como requisitos da primeira
capacidade do AI Video Editor, e não como uma limitação
do propósito geral do projeto.

Em caso de conflito sobre o escopo geral da arquitetura,
a TASK-001 estabelece que o AI Video Editor é um motor
genérico e extensível de automação de edição de vídeos.

As regras de segurança da especificação anterior
continuam aplicáveis.

---

## 6. Escopo desta atividade

### 6.1. Dentro do escopo

- Inicialização do projeto Python.
- Configuração do ambiente.
- Configuração de dependências.
- Estrutura arquitetural inicial.
- Infraestrutura de configuração.
- Infraestrutura inicial de logging.
- Infraestrutura inicial de erros.
- CLI inicial.
- Comando doctor.
- Comando version.
- Diagnóstico do Windows.
- Diagnóstico do FFmpeg.
- Diagnóstico do FFprobe.
- Diagnóstico do CapCut.
- Investigação de projetos locais do CapCut.
- Inspeção não destrutiva.
- Identificação de possibilidades de integração.
- Prova de conceito em projeto descartável.
- Testes das funcionalidades implementadas.
- Documentação do ambiente e das descobertas.

### 6.2. Fora do escopo

Não implementar nesta atividade:

- Motor completo de remoção de silêncios.
- SilenceDetector de produção.
- CutPlanner de produção.
- TimelineTransformer de produção.
- CapCutAdapter de produção.
- Sistema completo de backups.
- Sistema completo de transações.
- Servidor MCP.
- Skills.
- Integração com APIs de inteligência artificial.
- Whisper.
- Silero VAD.
- CrewAI.
- Interface gráfica.
- Aplicação web.
- Banco de dados.
- Infraestrutura em nuvem.
- Funcionalidades avançadas de edição.

Experimentos isolados de manipulação de timeline
são permitidos exclusivamente para a prova de conceito.

Não transformar scripts experimentais em componentes
de produção sem validação e revisão.

---

## 7. Stack tecnológica inicial

### 7.1. Tecnologias principais

- Python 3.12
- uv
- Git
- FFmpeg
- FFprobe
- Typer
- Rich
- Pydantic 2
- psutil

### 7.2. Bibliotecas padrão

Utilizar quando aplicável:

- pathlib
- subprocess
- logging
- json
- tomllib
- hashlib
- datetime
- enum
- typing
- dataclasses
- shutil
- tempfile
- platform
- os

### 7.3. Desenvolvimento e qualidade

- Pytest
- pytest-cov
- Ruff
- Mypy

Hypothesis poderá ser introduzido na atividade de
implementação do motor matemático de edição.

Não instalar dependências antecipadamente apenas porque
elas poderão ser utilizadas em funcionalidades futuras.

### 7.4. Integrações candidatas

Investigar:

- Integração oficial CapCut x Codex.
- pyCapCut.
- capcut_mcp.
- Formatos de projetos locais compatíveis.
- Adaptador próprio.

Essas ferramentas são candidatas de pesquisa.

Não adicionar bibliotecas comunitárias como dependências
obrigatórias antes de confirmar sua compatibilidade.

---

## 8. Etapa 1 — Inspeção do ambiente

Antes de criar arquivos, inspecionar o ambiente atual.

Verificar:

- Diretório atual.
- Estrutura existente.
- Existência de repositório Git.
- Estado do Git.
- Sistema operacional.
- Arquitetura do sistema.
- Versão do Python.
- Disponibilidade do uv.
- Disponibilidade do Git.
- Disponibilidade do FFmpeg.
- Disponibilidade do FFprobe.
- Existência de instalação do CapCut.
- Permissões disponíveis.
- Dependências previamente configuradas.

Não sobrescrever arquivos existentes sem necessidade.

Não remover configurações previamente criadas.

Não executar git reset, git clean ou outros comandos
destrutivos.

Não realizar commits ou push automaticamente sem
autorização específica do usuário.

Caso o ambiente não corresponda ao esperado, documentar
as diferenças e adaptar somente quando necessário.

Registrar os resultados em:

docs/research/environment-inspection.md

---

## 9. Etapa 2 — Estrutura inicial do projeto

Criar uma estrutura orientada a capacidades técnicas
e não a uma única funcionalidade de edição.

Estrutura de referência:

    ai-video-editor/
    |
    |-- src/
    |   `-- video_editor/
    |       |-- __init__.py
    |       |
    |       |-- core/
    |       |
    |       |-- application/
    |       |
    |       |-- capabilities/
    |       |
    |       |-- audio/
    |       |
    |       |-- video/
    |       |
    |       |-- editing/
    |       |
    |       |-- timeline/
    |       |
    |       |-- integrations/
    |       |   `-- capcut/
    |       |
    |       |-- services/
    |       |
    |       `-- cli/
    |
    |-- tests/
    |   |-- unit/
    |   |-- integration/
    |   |-- contract/
    |   |-- e2e/
    |   `-- fixtures/
    |
    |-- scripts/
    |
    |-- config/
    |   `-- default.toml
    |
    |-- docs/
    |   |-- architecture.md
    |   |-- development.md
    |   |-- compatibility.md
    |   |-- research/
    |   |-- adr/
    |   `-- tasks/
    |
    |-- workspace/
    |   |-- backups/
    |   |-- reports/
    |   |-- logs/
    |   |-- plans/
    |   |-- staging/
    |   `-- experiments/
    |
    |-- AGENTS.md
    |-- README.md
    |-- PROJECT_SPECIFICATION.md
    |-- pyproject.toml
    |-- uv.lock
    |-- .python-version
    `-- .gitignore

A estrutura acima representa os limites arquiteturais
pretendidos para o projeto.

Criar nesta atividade somente os pacotes e arquivos
necessários para as funcionalidades iniciais.

Documentar os demais diretórios planejados.

Não criar dezenas de módulos vazios ou classes sem
comportamento real apenas para reproduzir a estrutura.

### 9.1. Responsabilidades dos módulos

core/

Responsável por:

- Configuração.
- Contratos fundamentais.
- Tipos compartilhados.
- Exceções.
- Modelos genéricos.
- Constantes.
- Identificação de operações.

application/

Responsável por:

- Casos de uso.
- Orquestração.
- Coordenação de serviços.
- Fluxos de execução.

capabilities/

Responsável por organizar e disponibilizar capacidades
que poderão ser consumidas por interfaces e agentes.

Exemplos futuros:

- detect_silence
- split_segment
- remove_intervals
- move_segments
- inspect_project
- generate_captions

Nesta atividade, documentar esse conceito.

Não implementar um sistema complexo de plugins,
descoberta dinâmica ou registro de capacidades
sem necessidade funcional comprovada.

audio/

Responsável por operações técnicas relacionadas ao áudio.

video/

Responsável por operações técnicas relacionadas ao vídeo.

editing/

Responsável por operações genéricas de edição.

timeline/

Responsável por modelos, coordenadas temporais,
segmentos, trilhas e transformações de timeline.

integrations/

Responsável por comunicação com ferramentas externas.

services/

Responsável por serviços transversais, como:

- Backup.
- Recuperação.
- Logging.
- Diagnóstico.
- Integridade.
- Relatórios.
- Gerenciamento de transações.

cli/

Responsável exclusivamente pela interface de terminal.

Não colocar regras complexas de negócio na CLI.

---

## 10. Etapa 3 — Configuração do projeto Python

Utilizar uv para gerenciar o ambiente e as dependências.

Caso o projeto ainda não esteja inicializado, utilizar
os comandos apropriados para criar uma aplicação
Python com estrutura src.

Exemplos de referência:

    uv init --package --python 3.12

    uv add typer rich pydantic psutil

    uv add --dev pytest pytest-cov ruff mypy

    uv sync

Adaptar os comandos ao estado real do repositório.

Não executar novamente uv init sobre um projeto
previamente inicializado.

Configurar pyproject.toml com:

- Nome do projeto.
- Versão inicial 0.1.0.
- Descrição genérica do projeto.
- Versão suportada do Python.
- Dependências de produção.
- Dependências de desenvolvimento.
- Entry point da CLI.
- Configurações do Ruff.
- Configurações do Mypy.
- Configurações do Pytest.
- Configurações de cobertura.

Nome do pacote Python:

    video_editor

Nome do executável CLI:

    video-editor

Descrição do projeto:

    Extensible local video editing automation engine
    designed to expose reusable editing capabilities
    to AI agents and external interfaces.

Gerar e versionar:

- pyproject.toml
- uv.lock
- .python-version

Não versionar o ambiente virtual.

---

## 11. Etapa 4 — Configuração de qualidade

### 11.1. Ruff

Configurar:

- Lint.
- Formatação.
- Organização de imports.
- Identificação de código não utilizado.
- Regras relevantes de qualidade.
- Compatibilidade com Python 3.12.

Não habilitar regras arbitrárias que comprometam
a legibilidade ou introduzam complexidade desnecessária.

### 11.2. Mypy

Configurar verificação estática de tipos.

Priorizar:

- Tipagem de interfaces públicas.
- Tipagem de modelos.
- Tipagem de retornos.
- Tipagem de contratos.
- Tratamento explícito de valores opcionais.

Evitar uso indiscriminado de Any.

Não utilizar type: ignore sem justificativa.

### 11.3. Pytest

Configurar:

- Diretório de testes.
- Descoberta automática.
- Marcadores de teste.
- Fixtures compartilhadas.
- Execução independente do CapCut.

Marcadores sugeridos:

- unit
- integration
- contract
- e2e
- requires_ffmpeg
- requires_capcut
- requires_windows

Testes que dependam de aplicações externas deverão
identificar claramente seus pré-requisitos.

Testes ignorados não deverão ser contabilizados como
validação funcional aprovada.

---

## 12. Etapa 5 — Infraestrutura de configuração

Criar uma infraestrutura centralizada de configuração.

Utilizar Pydantic para validação dos dados.

Criar:

    config/default.toml

Configuração inicial:

    [application]
    name = "AI Video Editor"
    local_only = true

    [workspace]
    directory = "workspace"

    [integrations.capcut]
    enabled = true
    projects_directory = ""
    execution_mode = "auto"
    allow_unknown_schema = false
    allow_direct_write_when_open = false

    [tools.ffmpeg]
    executable = "ffmpeg"

    [tools.ffprobe]
    executable = "ffprobe"

    [logging]
    level = "INFO"
    directory = "workspace/logs"

Configurações relacionadas a presets de edição deverão
ser adicionadas durante a implementação da primeira
capacidade de remoção de silêncios.

Não acoplar a configuração global do projeto
a parâmetros específicos de silêncio.

### 12.1. Variáveis de ambiente

Suportar inicialmente, quando necessário:

- VIDEO_EDITOR_WORKSPACE
- CAPCUT_PROJECTS_DIR
- FFMPEG_PATH
- FFPROBE_PATH

Documentar a precedência da configuração.

Utilizar como princípio:

1. Argumentos explícitos da CLI.
2. Variáveis de ambiente.
3. Configuração personalizada.
4. Configuração padrão.

Validar a configuração antes de utilizá-la.

Não modificar variáveis de ambiente globais
do Windows automaticamente.

Garantir que a configuração padrão possa ser localizada
também quando a CLI for executada fora da raiz
do repositório.

---

## 13. Etapa 6 — Logging inicial

Criar uma infraestrutura reutilizável de logging.

Utilizar logging da biblioteca padrão do Python.

Suportar inicialmente:

- DEBUG
- INFO
- WARNING
- ERROR
- CRITICAL

Cada execução relevante deverá poder possuir um
identificador de operação.

Registrar:

- Comando executado.
- Data e hora.
- Nível do log.
- Componente responsável.
- Resultado.
- Erros encontrados.

Não registrar:

- Credenciais.
- Tokens.
- Conteúdo de áudio.
- Conteúdo de vídeo.
- Dados sensíveis desnecessários.

Utilizar arquivos de log dentro do workspace.

Não modificar a configuração global de logging
durante a importação de módulos.

Quando a CLI utilizar saída JSON, mensagens
operacionais deverão ser direcionadas ao stderr.

---

## 14. Etapa 7 — Tratamento de erros

Criar uma estrutura inicial de exceções.

Exemplos:

- VideoEditorError
- ConfigurationError
- DependencyNotFoundError
- EnvironmentError
- ProjectNotFoundError
- UnsupportedIntegrationError

Criar somente exceções que possuam utilização real
nesta atividade.

As exceções futuras deverão ser adicionadas conforme
novas capacidades forem implementadas.

Não utilizar exceções genéricas para ocultar erros.

As mensagens deverão informar:

- O problema encontrado.
- O componente relacionado.
- A causa conhecida.
- Uma possível ação corretiva.

Não capturar Exception indiscriminadamente dentro
da lógica de negócio.

A fronteira da CLI deverá possuir tratamento
adequado de erros inesperados.

---

## 15. Etapa 8 — Implementação inicial da CLI

Utilizar Typer.

Utilizar Rich para a apresentação de informações
no terminal quando apropriado.

A CLI inicial deverá disponibilizar apenas comandos
que possuam implementação funcional.

Comandos obrigatórios nesta atividade:

    video-editor --help

    video-editor version

    video-editor doctor

    video-editor doctor --json

Não criar comandos falsos ou placeholders que
aparentem executar funcionalidades ainda inexistentes.

### 15.1. Comando version

Apresentar a versão atual do projeto.

A versão deverá ser obtida da fonte oficial
de versionamento do pacote.

Não duplicar manualmente a versão em vários arquivos.

### 15.2. Comando doctor

O comando doctor será responsável por realizar
o diagnóstico inicial do ambiente.

Verificar:

- Sistema operacional.
- Versão do Windows.
- Arquitetura.
- Versão do Python.
- Versão do projeto.
- Disponibilidade do FFmpeg.
- Versão do FFmpeg.
- Disponibilidade do FFprobe.
- Versão do FFprobe.
- Instalação do CapCut.
- Versão do CapCut, quando identificável.
- Processos relevantes do CapCut.
- Diretório de projetos configurado.
- Existência do diretório de projetos.
- Permissão de leitura.
- Configuração do workspace.
- Disponibilidade de espaço em disco.
- Estado conhecido da integração.

O doctor deverá ser uma operação não destrutiva.

Não modificar projetos do CapCut.

Não instalar dependências automaticamente.

Não encerrar processos.

Não modificar arquivos da instalação.

### 15.3. Estados de diagnóstico

Utilizar estados como:

- PASSED
- WARNING
- FAILED
- NOT_DETECTED
- NOT_VERIFIED

Não apresentar como aprovado um requisito que
não pôde ser verificado.

### 15.4. Exemplo de saída

    AI Video Editor - Environment Diagnostics

    Python:           PASSED
    FFmpeg:           PASSED
    FFprobe:          PASSED
    Windows:          PASSED
    CapCut:           PASSED
    Projects:         PASSED
    Workspace:        PASSED
    Integration:      NOT_VERIFIED

    Environment status: READY_WITH_WARNINGS

O diagnóstico deverá diferenciar:

- Ambiente apto para desenvolvimento.
- Ambiente apto para análise de mídia.
- Ambiente apto para inspeção do CapCut.
- Ambiente apto para edição de projetos.

A presença do CapCut instalado não comprova
que a integração está funcional.

### 15.5. Saída JSON

O comando:

    video-editor doctor --json

Deverá retornar um JSON válido e estruturado.

Exemplo:

    {
      "application": "AI Video Editor",
      "version": "0.1.0",
      "platform": "Windows",
      "status": "READY_WITH_WARNINGS",
      "checks": [
        {
          "name": "python",
          "status": "PASSED",
          "version": "3.12.x"
        },
        {
          "name": "capcut_integration",
          "status": "NOT_VERIFIED"
        }
      ]
    }

Os valores apresentados deverão refletir resultados
reais do ambiente, e não dados estáticos de exemplo.

---

## 16. Etapa 9 — Investigação da integração com CapCut

Esta etapa possui prioridade técnica.

O objetivo é identificar se a instalação local
do CapCut permite edição automatizada e segura
de projetos existentes.

### 16.1. Investigar integração oficial

Consultar documentação atual do CapCut.

Investigar:

- CapCut x Codex.
- APIs oficiais disponíveis.
- Skills oficiais disponíveis.
- SDKs disponíveis.
- Operações de edição suportadas.
- Mecanismos de autenticação.
- Acesso a projetos locais.
- Acesso a projetos existentes.
- Manipulação de timeline.
- Edição com o CapCut aberto.
- Persistência das alterações.
- Possibilidade de utilização por Python.
- Dependências externas.
- Necessidade de processamento em nuvem.
- Limitações de uso.

Não assumir que uma integração oficial oferece
edição direta de projetos locais.

Não inventar endpoints, comandos ou APIs.

Registrar as fontes consultadas, datas de consulta
e limitações identificadas.

### 16.2. Investigar alternativas comunitárias

Avaliar inicialmente:

https://github.com/GuanYixuan/pyCapCut

https://github.com/mynrd/capcut_mcp

Investigar:

- Funcionalidades.
- Versões suportadas.
- Compatibilidade com Windows.
- Compatibilidade com a instalação local.
- Suporte a projetos existentes.
- Suporte a operações de timeline.
- Dependências.
- Licença.
- Histórico de manutenção.
- Limitações conhecidas.
- Estratégias de backup.
- Riscos de utilização.

Não executar código de terceiros sem inspeção prévia.

Não instalar ferramentas que solicitem acesso
desnecessário aos projetos do usuário.

### 16.3. Localizar projetos locais

Investigar inicialmente o caminho:

    %LOCALAPPDATA%\CapCut\User Data\Projects\com.lveditor.draft\

Esse caminho é apenas uma hipótese inicial.

Identificar o caminho efetivamente utilizado
pela instalação presente no ambiente.

Considerar:

- Caminhos personalizados.
- Diferentes versões do CapCut.
- Diretórios alternativos.
- Projetos locais.
- Projetos sincronizados.
- Projetos não disponíveis localmente.

Não realizar varreduras indiscriminadas em todos
os arquivos pessoais do usuário.

### 16.4. Inspeção de projetos

Realizar inicialmente operações somente leitura.

Identificar:

- Nome do projeto.
- ID.
- Diretório.
- Arquivos de metadados.
- Arquivos responsáveis pela timeline.
- Formato dos dados.
- Estrutura dos materiais.
- Estrutura das trilhas.
- Estrutura dos segmentos.
- Referências de mídia.
- Unidade temporal.
- Arquivos espelhados.
- Arquivos temporários.
- Mecanismos de salvamento.

Investigar arquivos como:

- draft_content.json
- draft_meta_info.json
- draft_info.json

Esses nomes são candidatos de investigação.

Não assumir que todos existem.

Não assumir que são suficientes para modificar
uma timeline.

Caso o formato esteja criptografado ou seja
desconhecido, registrar a limitação.

Não contornar criptografia ou mecanismos
de proteção do CapCut.

---

## 17. Etapa 10 — Prova de conceito

Realizar somente em projetos descartáveis.

Nunca utilizar um projeto de produção para
experimentos de escrita.

### 17.1. Preparação

Utilizar um vídeo de teste contendo:

- Uma única trilha.
- Áudio incorporado.
- Velocidade 1x.
- Duração conhecida.
- Nenhum efeito.
- Nenhuma legenda.
- Nenhuma transição.

Gerar mídia sintética utilizando FFmpeg,
quando necessário.

Não utilizar vídeos pessoais sem autorização.

### 17.2. Experimento A — Estado original

Registrar:

- Arquivos do projeto.
- Checksums.
- Estrutura da timeline.
- Identificadores.
- Referências dos materiais.
- Duração original.

Criar uma cópia de segurança do projeto
descartável antes de qualquer escrita.

### 17.3. Experimento B — Corte manual

Realizar ou solicitar um corte manual no CapCut.

Comparar:

- Estado anterior.
- Estado posterior.
- Segmentos.
- Identificadores.
- Durações.
- Referências.
- Arquivos modificados.

Identificar quais alterações são necessárias
para representar um corte.

### 17.4. Experimento C — Corte programático

Reproduzir um corte simples através de código
ou integração oficialmente suportada.

Exemplo:

Vídeo original:

    0s - 15s

Intervalo removido:

    5s - 8s

Resultado esperado:

    Segmento 1:
        source: 0s - 5s
        target: 0s - 5s

    Segmento 2:
        source: 8s - 15s
        target: 5s - 12s

Validar:

- Integridade dos segmentos.
- Continuidade da timeline.
- Duração final de 12 segundos.
- Referência ao arquivo original.
- Integridade do arquivo de mídia.

O objetivo deste experimento é validar uma
operação genérica de edição.

Não implementar detecção automática de silêncio
nesta etapa.

### 17.5. Experimento D — Validação no CapCut

Verificar, quando houver acesso ao ambiente:

- Abertura do projeto modificado.
- Visualização dos segmentos.
- Reprodução.
- Sincronização entre áudio e vídeo.
- Possibilidade de editar os segmentos.
- Salvamento.
- Fechamento.
- Reabertura.
- Persistência das alterações.

Se não houver acesso à interface gráfica, registrar
as verificações pendentes.

Não afirmar que o projeto funciona no CapCut
com base apenas na validação de arquivos JSON.

### 17.6. Experimento E — Restauração

Restaurar o estado original do projeto descartável.

Verificar:

- Integridade dos arquivos restaurados.
- Duração original.
- Referências originais.
- Checksums.
- Abertura do projeto, quando possível.

O mecanismo de backup experimental deverá ser
suficiente para restaurar o projeto descartável.

Não implementar ainda o BackupManager completo
de produção.

---

## 18. Etapa 11 — CapCut aberto versus fechado

Investigar se a integração permite operar enquanto
o CapCut está aberto.

Classificar a compatibilidade em:

- NOT_VERIFIED
- LIVE_SUPPORTED
- OFFLINE_ONLY
- UNSUPPORTED

### 18.1. NOT_VERIFIED

A compatibilidade ainda não foi comprovada.

Não permitir edição de produção.

### 18.2. LIVE_SUPPORTED

Existe uma integração que permite modificar um
projeto aberto de maneira segura e comprovada.

Validar:

- Atualização da timeline.
- Concorrência.
- Autosave.
- Persistência.
- Salvamento.
- Reabertura.
- Recuperação.

### 18.3. OFFLINE_ONLY

A integração funciona somente quando o CapCut
está fechado.

Nesse caso, o fechamento do editor será um
pré-requisito para futuras operações de escrita.

### 18.4. UNSUPPORTED

Nenhuma estratégia segura foi identificada.

Documentar os bloqueios encontrados.

Não realizar tentativas de escrita em formatos
não compreendidos.

### 18.5. Restrições obrigatórias

Nunca modificar diretamente arquivos de um
projeto aberto no CapCut.

Não considerar que a ausência de um lock de arquivo
do Windows representa autorização para escrever.

Não encerrar o CapCut automaticamente.

Não sobrescrever alterações produzidas pelo autosave.

A edição com o CapCut aberto somente poderá ocorrer
por uma integração especificamente validada para
essa finalidade.

---

## 19. Etapa 12 — Documentação arquitetural

Criar:

    docs/architecture.md

Documentar:

- Propósito do AI Video Editor.
- Arquitetura modular.
- Separação entre agente, skills e motor.
- Responsabilidades dos módulos.
- Fluxo de execução.
- Dependências entre componentes.
- Estratégia de integração.
- Estratégia de extensibilidade.
- Limitações atuais.
- Capacidades planejadas.
- Capacidades efetivamente implementadas.

A documentação deverá estabelecer que:

1. Existe um único projeto principal.
2. O projeto disponibiliza operações reutilizáveis.
3. Skills orientam a utilização das operações.
4. A CLI é uma interface de entrada.
5. O MCP poderá ser uma interface futura.
6. A lógica de negócio não depende da CLI.
7. A lógica de edição não depende de uma LLM.
8. Integrações específicas ficam em adaptadores.
9. Segurança e integridade são responsabilidades
   obrigatórias do código.
10. Novas funcionalidades não devem exigir a criação
    de projetos de software independentes.

---

## 20. Etapa 13 — Architecture Decision Records

Criar:

    docs/adr/

Registrar decisões efetivamente tomadas.

ADRs iniciais sugeridos:

- ADR-001 — Python como linguagem principal.
- ADR-002 — Arquitetura baseada em capacidades.
- ADR-003 — Separação entre skills e execução.
- ADR-004 — Independência da interface CLI.
- ADR-005 — Integração inicial com CapCut.
- ADR-006 — Processamento local.
- ADR-007 — Estratégia de compatibilidade do CapCut.

Cada ADR deverá conter:

- Título.
- Data.
- Status.
- Contexto.
- Problema.
- Alternativas consideradas.
- Decisão.
- Justificativa.
- Consequências.
- Evidências.

Estados possíveis:

- PROPOSED
- ACCEPTED
- REJECTED
- SUPERSEDED

Não marcar como ACCEPTED uma estratégia de integração
que ainda não foi comprovada.

---

## 21. Etapa 14 — AGENTS.md

Criar ou atualizar o AGENTS.md na raiz do projeto.

Esse arquivo deverá conter instruções permanentes
para agentes que trabalham no repositório.

O AGENTS.md não deverá ser uma cópia integral
da especificação técnica.

Deverá ser objetivo e conter regras transversais.

Conteúdo obrigatório:

### Project Purpose

O AI Video Editor é um motor extensível de automação
de edição de vídeos.

Não é um removedor de silêncios dedicado.

### Architecture

- Preservar a arquitetura modular.
- Separar lógica de negócio das interfaces.
- Separar capacidades técnicas das skills.
- Manter integrações externas isoladas.
- Reutilizar componentes existentes.
- Evitar duplicação de código.
- Evitar abstrações prematuras.

### Scope Management

- Trabalhar exclusivamente na atividade solicitada.
- Não antecipar implementações futuras.
- Não alterar o escopo sem justificativa.
- Não adicionar dependências desnecessárias.
- Documentar decisões relevantes.

### Safety

- Nunca alterar arquivos de mídia originais.
- Nunca modificar projetos de produção em testes.
- Nunca escrever em formatos desconhecidos.
- Nunca inventar APIs ou contratos externos.
- Nunca contornar mecanismos de segurança.
- Nunca encerrar processos do usuário sem autorização.
- Nunca ocultar falhas.
- Nunca declarar validação sem evidências.

### Quality

- Utilizar tipagem explícita.
- Criar testes junto com funcionalidades.
- Executar testes relevantes.
- Executar lint e formatação.
- Manter documentação atualizada.
- Priorizar comportamento verificável.

### External Integrations

- Consultar documentação atual.
- Validar compatibilidade com a versão instalada.
- Documentar limitações.
- Manter código de integração isolado.
- Não transformar hipóteses em requisitos confirmados.

### Completion Report

Ao concluir uma atividade, informar:

- Arquivos criados.
- Arquivos modificados.
- Funcionalidades implementadas.
- Decisões tomadas.
- Comandos executados.
- Testes executados.
- Resultados.
- Limitações.
- Bloqueios.
- Próximas atividades recomendadas.

---

## 22. Etapa 15 — README.md

Criar um README representando o propósito geral
do projeto.

Não utilizar uma descrição que limite a aplicação
à remoção de silêncios.

Estrutura sugerida:

# AI Video Editor

## Overview

Descrição do motor de automação de edição de vídeos.

## Architecture

Resumo dos componentes principais.

## Current Capabilities

Listar exclusivamente funcionalidades implementadas.

## Planned Capabilities

Listar funcionalidades futuras.

## Requirements

Dependências de sistema.

## Installation

Instruções de configuração.

## Development

Comandos de desenvolvimento.

## CLI Usage

Comandos disponíveis.

## Testing

Execução de testes.

## CapCut Compatibility

Versões e estratégias validadas.

## Security

Políticas de segurança.

## Project Status

Estado atual do desenvolvimento.

Não apresentar funcionalidades futuras como
funcionalidades disponíveis.

---

## 23. Etapa 16 — Gitignore

Configurar exclusões adequadas.

Não versionar:

- .venv/
- __pycache__/
- *.pyc
- .pytest_cache/
- .mypy_cache/
- .ruff_cache/
- .coverage
- htmlcov/
- build/
- dist/
- *.egg-info/
- Arquivos .env com credenciais.
- Logs.
- Backups.
- Planos de edição privados.
- Projetos reais do CapCut.
- Vídeos pessoais.
- Áudios pessoais.
- Arquivos temporários.
- Conteúdo do workspace.
- Resultados brutos de experimentos.

Fixtures sintéticas pequenas e autorizadas poderão
ser versionadas quando houver justificativa.

Garantir que documentação, configuração padrão,
scripts e arquivos de dependências continuem
versionáveis.

---

## 24. Estratégia de segurança

Durante toda a execução desta atividade:

1. Trabalhar com o menor privilégio necessário.
2. Não solicitar acesso administrativo por padrão.
3. Não modificar o registro do Windows.
4. Não modificar arquivos de instalação do CapCut.
5. Não desabilitar atualizações.
6. Não alterar configurações de segurança.
7. Não encerrar processos.
8. Não apagar arquivos pessoais.
9. Não alterar mídias originais.
10. Não modificar projetos de produção.
11. Não enviar informações privadas para serviços externos.
12. Não executar código comunitário sem inspeção.
13. Não realizar operações destrutivas no Git.
14. Não contornar permissões do ambiente.
15. Não realizar escrita em formatos incompatíveis.

Respeitar os mecanismos de autorização do ambiente
em que o Codex está sendo executado.

Se uma operação exigir permissões adicionais,
informar a justificativa e utilizar os mecanismos
de aprovação disponíveis.

---

## 25. Estratégia de testes desta atividade

### 25.1. Testes unitários

Implementar testes para:

- Configuração padrão.
- Configuração inválida.
- Variáveis de ambiente.
- Resolução de diretórios.
- Detecção de dependências.
- Tratamento de dependências ausentes.
- Parsing de versões.
- Modelos de diagnóstico.
- Estados de diagnóstico.
- Tratamento de erros.
- Saída JSON.

### 25.2. Testes da CLI

Utilizar ferramentas de teste do Typer.

Validar:

- --help
- version
- doctor
- doctor --json
- Argumentos inválidos.
- Exit codes.
- Mensagens de erro.
- Separação entre stdout e stderr.

### 25.3. Testes de integração

Quando os pré-requisitos estiverem disponíveis:

- Executar FFmpeg real.
- Executar FFprobe real.
- Inspecionar o ambiente Windows.
- Verificar instalação do CapCut.
- Verificar diretório de projetos.
- Realizar inspeção somente leitura.

### 25.4. Testes de segurança

Validar:

- Ausência de escrita em projetos durante doctor.
- Ausência de alteração de mídia.
- Ausência de encerramento de processos.
- Ausência de execução arbitrária de comandos.
- Tratamento de caminhos inexistentes.
- Tratamento de permissões insuficientes.
- Tratamento de executáveis inexistentes.

### 25.5. Testes da prova de conceito

Registrar separadamente:

- Validação estrutural.
- Validação de corte.
- Validação de duração.
- Validação de integridade.
- Validação de abertura no CapCut.
- Validação de reprodução.
- Validação de salvamento.
- Validação de reabertura.
- Validação de restauração.

Não contabilizar testes simulados como comprovação
de compatibilidade real com o CapCut.

---

## 26. Comandos de validação

Executar, conforme as ferramentas configuradas:

    uv sync --locked

    uv run ruff check .

    uv run ruff format --check .

    uv run mypy src

    uv run pytest

    uv run pytest --cov=video_editor --cov-branch --cov-report=term-missing

    uv run video-editor --help

    uv run video-editor version

    uv run video-editor doctor

    uv run video-editor doctor --json

Corrigir falhas relacionadas às funcionalidades
implementadas nesta atividade.

Não desabilitar regras ou testes simplesmente
para obter uma execução aprovada.

Registrar os resultados reais.

---

## 27. Critérios de aceitação

### CA-001 — Estrutura inicial

Given um repositório disponível

When o bootstrap for concluído

Then deverá existir uma estrutura Python funcional,
modular e documentada.

### CA-002 — Propósito genérico

Given a documentação do projeto

When sua arquitetura for analisada

Then deverá estar explícito que o projeto suporta
a evolução de múltiplas capacidades de edição.

And não deverá estar restrito à remoção de silêncios.

### CA-003 — Ambiente reproduzível

Given as dependências declaradas

When uv sync --locked for executado

Then o ambiente deverá ser reproduzível.

### CA-004 — CLI inicial

Given o ambiente configurado

When video-editor --help for executado

Then os comandos implementados deverão ser
apresentados corretamente.

### CA-005 — Diagnóstico

Given um ambiente Windows

When doctor for executado

Then os componentes relevantes deverão ser
verificados e seus estados apresentados.

### CA-006 — Dependência ausente

Given FFmpeg ou FFprobe indisponível

When doctor for executado

Then a ausência deverá ser reportada corretamente.

And a aplicação não deverá encerrar com um erro
inesperado ou instalar componentes automaticamente.

### CA-007 — Saída estruturada

Given a execução de doctor --json

When o comando terminar

Then stdout deverá conter um JSON válido.

### CA-008 — Segurança

Given projetos reais do CapCut

When as atividades de diagnóstico forem executadas

Then seus arquivos deverão permanecer inalterados.

### CA-009 — Instruções permanentes

Given a existência do AGENTS.md

When outro agente analisar o projeto

Then deverá compreender os limites arquiteturais,
regras de segurança e padrões de desenvolvimento.

### CA-010 — Pesquisa técnica

Given a investigação do CapCut

When a pesquisa for concluída

Then as alternativas, limitações, fontes e
descobertas deverão estar documentadas.

### CA-011 — Prova de conceito

Given um projeto descartável compatível

When uma estratégia segura de integração estiver
disponível

Then um corte simples deverá ser reproduzido
e validado conforme o ambiente permitir.

### CA-012 — Transparência de compatibilidade

Given uma integração ainda não comprovada

When os resultados forem registrados

Then a compatibilidade deverá permanecer
NOT_VERIFIED ou UNSUPPORTED.

### CA-013 — Qualidade

Given as funcionalidades implementadas

When os testes e ferramentas de qualidade forem
executados

Then os resultados deverão estar registrados.

And falhas relevantes deverão estar corrigidas
ou explicitamente documentadas como bloqueios.

### CA-014 — Controle de escopo

Given a conclusão da TASK-001

When o código for inspecionado

Then não deverá existir implementação antecipada
de funcionalidades avançadas de edição.

---

## 28. Entregáveis obrigatórios

Ao finalizar a atividade, entregar:

### Código

- Projeto Python inicial.
- Configuração de dependências.
- CLI inicial.
- Comando version.
- Comando doctor.
- Modelos de configuração.
- Infraestrutura de logging.
- Tratamento inicial de erros.
- Testes automatizados.

### Configuração

- pyproject.toml
- uv.lock
- .python-version
- .gitignore
- config/default.toml

### Documentação

- README.md
- AGENTS.md
- docs/architecture.md
- docs/development.md
- docs/compatibility.md
- docs/research/environment-inspection.md
- docs/research/capcut-integration-spike.md
- docs/adr/

### Pesquisa

- Inventário do ambiente.
- Versão identificada do CapCut.
- Localização dos projetos.
- Estratégias de integração analisadas.
- Limitações identificadas.
- Estado de compatibilidade.
- Evidências da prova de conceito, quando possível.

### Qualidade

- Resultado dos testes.
- Resultado do lint.
- Resultado da formatação.
- Resultado da análise estática.
- Resultado da cobertura.

---

## 29. Relatório final da atividade

Criar:

    docs/tasks/TASK-001-REPORT.md

Utilizar a seguinte estrutura:

# TASK-001 — Completion Report

## 1. Summary

Resumo do trabalho executado.

## 2. Environment

Ambiente identificado.

## 3. Implemented Components

Componentes implementados.

## 4. Files Created

Arquivos criados.

## 5. Files Modified

Arquivos modificados.

## 6. Architecture Decisions

Decisões técnicas.

## 7. Commands Executed

Comandos executados.

## 8. Test Results

Resultados dos testes.

## 9. Quality Results

Resultados das ferramentas de qualidade.

## 10. CapCut Research

Descobertas relacionadas ao CapCut.

## 11. Proof of Concept

Experimentos e evidências.

## 12. Compatibility Status

Estado real da compatibilidade.

## 13. Security Verification

Verificações de segurança realizadas.

## 14. Known Limitations

Limitações conhecidas.

## 15. Blockers

Bloqueios encontrados.

## 16. Pending Manual Validations

Validações que dependem do usuário ou da interface
gráfica do CapCut.

## 17. Recommended Next Task

Recomendação para a próxima atividade.

## 18. Final Status

Classificar separadamente:

- Project Bootstrap
- Environment Diagnostics
- CapCut Research
- CapCut Proof of Concept
- Automated Tests
- Manual Validation

Utilizar estados:

- COMPLETED
- PARTIALLY_COMPLETED
- BLOCKED
- NOT_STARTED
- PENDING_MANUAL_VALIDATION

Não declarar a atividade integralmente concluída
se existirem critérios obrigatórios pendentes.

---

## 30. Definition of Done

O bootstrap será considerado concluído quando:

- [ ] Estrutura inicial funcional.
- [ ] Python configurado.
- [ ] uv configurado.
- [ ] Dependências declaradas.
- [ ] uv.lock gerado.
- [ ] CLI funcional.
- [ ] Comando version funcional.
- [ ] Comando doctor funcional.
- [ ] Saída JSON funcional.
- [ ] Configuração centralizada.
- [ ] Logging inicial.
- [ ] Tratamento inicial de erros.
- [ ] Testes automatizados executados.
- [ ] Ruff executado.
- [ ] Mypy executado.
- [ ] README criado.
- [ ] AGENTS.md criado.
- [ ] Arquitetura documentada.
- [ ] Estratégia de extensibilidade documentada.
- [ ] Gitignore configurado.
- [ ] Relatório da atividade criado.

A pesquisa de integração será considerada concluída
quando:

- [ ] Ambiente do CapCut investigado.
- [ ] Versão identificada ou limitação registrada.
- [ ] Diretórios investigados.
- [ ] Integração oficial investigada.
- [ ] Alternativas comunitárias avaliadas.
- [ ] Formato local investigado.
- [ ] Estado de compatibilidade registrado.
- [ ] Evidências documentadas.

A prova de conceito será considerada validada quando:

- [ ] Projeto descartável utilizado.
- [ ] Backup experimental criado.
- [ ] Corte programático realizado.
- [ ] Timeline resultante validada.
- [ ] Arquivo original preservado.
- [ ] Projeto aberto no CapCut.
- [ ] Reprodução validada.
- [ ] Salvamento validado.
- [ ] Reabertura validada.
- [ ] Restauração validada.

Se a prova de conceito estiver bloqueada,
o bootstrap poderá ser concluído separadamente.

Entretanto, nenhuma integração de produção poderá
ser declarada funcional até a aprovação dos
critérios correspondentes.

---

## 31. Instruções finais de execução

Executar esta atividade incrementalmente.

Ordem recomendada:

1. Inspecionar o repositório.
2. Ler a documentação existente.
3. Inspecionar o ambiente.
4. Apresentar um plano técnico resumido.
5. Configurar o projeto.
6. Implementar a infraestrutura inicial.
7. Implementar a CLI.
8. Implementar os testes.
9. Investigar o CapCut.
10. Executar a prova de conceito, se viável.
11. Validar qualidade.
12. Atualizar a documentação.
13. Gerar o relatório final.

Não interromper etapas independentes do bootstrap
apenas porque a integração com o CapCut apresenta
um bloqueio.

Não contornar bloqueios de segurança.

Se uma etapa depender de interação manual com
o CapCut, documentar o procedimento exato que
o usuário deverá executar.

Continuar as demais tarefas independentes
que possam ser concluídas com segurança.

Não iniciar a implementação da remoção automática
de silêncios nesta atividade.

Não implementar outras funcionalidades de edição.

Não criar skills nesta atividade.

Não implementar o servidor MCP nesta atividade.

Ao concluir, apresentar o relatório final e indicar
o estado real de cada entregável.

Aguardar uma nova atividade antes de avançar
para funcionalidades adicionais.

---

END OF TASK-001
