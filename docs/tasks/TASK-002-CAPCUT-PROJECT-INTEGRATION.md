
# TASK-002 — CapCut Project Integration

## 1. Identificação

- Projeto: AI Video Editor
- Task: TASK-002
- Tipo: Feature Development
- Prioridade: P0
- Plataforma: Windows
- Editor inicial: CapCut Desktop
- Repositório:
  https://github.com/Lapidatto/capcut-ai-editor
- Dependências: TASK-001 e TASK-001.1

---

## 2. Contexto

O AI Video Editor é um motor local e extensível
de automação de edição de vídeos.

A remoção automática de silêncios será sua primeira
funcionalidade completa, mas não representa uma
limitação do propósito geral do projeto.

O projeto deverá disponibilizar capacidades técnicas
reutilizáveis por diferentes agentes e skills.

As skills serão responsáveis por orientar o agente
sobre quais capacidades utilizar, em qual sequência
e com quais parâmetros.

O código será responsável pela execução, validação,
processamento, segurança e tratamento de erros.

A TASK-001 estabeleceu a estrutura inicial.

A TASK-001.1 corrigiu problemas da fundação e comprovou
a possibilidade de editar programaticamente um projeto
descartável do CapCut Desktop.

A prova de conceito foi realizada com sucesso em um
projeto simples, utilizando edição offline.

Agora precisamos transformar o conhecimento adquirido
nessa prova de conceito em uma integração reutilizável.

---

## 3. Diretrizes obrigatórias

Antes de iniciar, ler o AGENTS.md local.

As diretrizes atualizadas do AGENTS.md deverão
orientar toda esta implementação.

Priorizar:

- Entrega funcional.
- Simplicidade.
- Reutilização de código.
- Processamento local.
- Baixo consumo de tokens.
- Tratamento claro de erros.
- Segurança essencial.
- Arquitetura extensível.

Não introduzir complexidade desnecessária.

Não criar componentes antecipadamente para
funcionalidades que ainda não existem.

Não reconstruir componentes que já funcionam.

Os testes automatizados são exclusivamente ferramentas
de desenvolvimento e não deverão ser executados
durante a utilização normal do software.

---

## 4. Documentos de referência

Consultar:

- AGENTS.md
- README.md
- docs/architecture.md
- docs/compatibility.md
- docs/tasks/TASK-001-REPORT.md
- docs/tasks/TASK-001.1-REPORT.md
- docs/research/capcut-integration-spike.md

Consultar também os artefatos locais da prova
de conceito:

    workspace/experiments/capcut-poc/

Esses artefatos não estão disponíveis no GitHub,
pois são arquivos experimentais locais.

Utilizar as evidências existentes para compreender
a estrutura real dos projetos do CapCut.

Não repetir investigações já concluídas quando
as evidências existentes forem suficientes.

---

## 5. Objetivo principal

Implementar uma camada reutilizável de integração
com projetos existentes do CapCut Desktop.

Ao finalizar esta atividade, o sistema deverá
conseguir:

1. Localizar os projetos existentes.
2. Identificar um projeto específico.
3. Ler seus metadados.
4. Interpretar sua timeline.
5. Identificar trilhas e segmentos.
6. Identificar os arquivos de mídia utilizados.
7. Identificar os intervalos de origem dos segmentos.
8. Identificar suas posições na timeline.
9. Identificar estruturas incompatíveis.
10. Retornar informações estruturadas.
11. Reportar erros de maneira objetiva.

A TASK-002 deverá fornecer os dados necessários
para que a TASK-003 consiga analisar o áudio
dos vídeos presentes na timeline.

Todas as novas operações desta atividade
deverão ser somente leitura.

---

## 6. Escopo

### Dentro do escopo

- Descoberta de projetos.
- Seleção de projetos.
- Leitura de metadados.
- Leitura da timeline.
- Identificação de trilhas.
- Identificação de segmentos.
- Identificação de mídias.
- Normalização dos dados.
- Validação básica de compatibilidade.
- Interface CLI.
- Saída JSON.
- Tratamento de erros.
- Logs.
- Testes essenciais de desenvolvimento.
- Documentação das capacidades implementadas.

### Fora do escopo

- Detecção de silêncios.
- Processamento avançado de áudio.
- Alteração da timeline.
- Aplicação de cortes.
- Exportação de vídeos.
- Sistema completo de backups.
- Gerenciamento de versões de projetos.
- Servidor MCP.
- Criação de skills.
- Integração com LLM.
- Interface gráfica.
- Novas integrações com outros editores.

Não implementar funcionalidades pertencentes
às próximas atividades.

---

## 7. Etapa 1 — Aproveitamento da prova de conceito

Revisar os artefatos produzidos na TASK-001.1.

Identificar e documentar:

- Arquivos responsáveis pela timeline.
- Arquivos responsáveis pelos metadados.
- Relacionamento entre arquivos principais
  e arquivos espelhados.
- Identificadores dos projetos.
- Identificadores das trilhas.
- Identificadores dos segmentos.
- Identificadores dos materiais.
- Referências aos arquivos de mídia.
- Unidades temporais.
- Estruturas utilizadas para representar cortes.

A prova de conceito demonstrou que a versão
testada do CapCut possui múltiplos arquivos
relacionados ao estado da timeline.

A integração deverá considerar essa característica.

Utilizar o conhecimento adquirido no experimento
sem transformar diretamente o script experimental
em código de produção.

Não repetir a prova de conceito de corte nesta
atividade, salvo se for necessário esclarecer
uma informação técnica indispensável.

---

## 8. Etapa 2 — Estrutura da integração

Expandir a estrutura existente de maneira simples.

Estrutura sugerida:

    src/video_editor/
      core/
        models/
          project.py
          timeline.py
          media.py

      application/
        doctor.py
        projects.py

      integrations/
        capcut/
          discovery.py
          reader.py
          normalizer.py

      cli/
        main.py

A estrutura é uma referência, não uma obrigação
de criar exatamente esses arquivos.

Reutilizar os componentes existentes.

Não criar classes vazias, interfaces especulativas
ou frameworks de plugins.

Manter os seguintes limites:

- Core: modelos genéricos.
- Application: coordenação das operações.
- Integrations: particularidades do CapCut.
- CLI: entrada e apresentação dos resultados.

A lógica específica do CapCut não deverá
ser incorporada aos modelos genéricos.

---

## 9. Etapa 3 — Descoberta de projetos

Implementar uma capacidade reutilizável para
localizar projetos locais do CapCut.

Utilizar o diretório configurado no projeto.

Considerar como caminho padrão candidato:

    %LOCALAPPDATA%\CapCut\User Data\Projects\com.lveditor.draft\

Não assumir que esse caminho será igual em
todas as instalações.

Reutilizar a infraestrutura de configuração
existente.

A descoberta deverá retornar:

- Nome do projeto.
- Identificador.
- Caminho.
- Duração, quando disponível.
- Estado de leitura.

Permitir selecionar um projeto por:

- Nome.
- ID.
- Caminho autorizado.

Caso existam projetos com o mesmo nome,
informar a ambiguidade e solicitar o ID.

Não selecionar arbitrariamente um projeto.

Tratar diretórios inexistentes, arquivos
inválidos e problemas de permissão.

Um projeto inválido não deverá necessariamente
impedir a descoberta dos demais.

Não realizar varreduras indiscriminadas
no computador do usuário.

---

## 10. Etapa 4 — Leitura dos projetos

Implementar um leitor dos formatos locais
identificados durante a prova de conceito.

O leitor deverá extrair:

- Identificação do projeto.
- Duração da timeline.
- Configurações relevantes.
- Trilhas.
- Segmentos.
- Materiais.
- Referências de mídia.
- Intervalos de origem.
- Intervalos de destino.
- Velocidade de reprodução, quando conhecida.

A implementação deverá considerar os arquivos
espelhados identificados no Technical Spike.

Caso existam informações conflitantes entre
arquivos relevantes, reportar o problema.

Não assumir arbitrariamente qual arquivo
possui a informação correta.

Caso o formato seja desconhecido ou incompatível,
retornar um erro claro.

Não tentar descriptografar formatos protegidos.

Não modificar ou corrigir automaticamente
arquivos do CapCut.

Se o projeto estiver aberto, a leitura poderá
ocorrer somente quando for possível obter um
estado consistente.

Não confundir leitura com autorização de escrita.

---

## 11. Etapa 5 — Modelos genéricos

Criar modelos tipados que representem os dados
necessários para as próximas capacidades.

Utilizar microssegundos inteiros para
representação temporal interna.

### Project

Campos mínimos:

- project_id
- project_name
- project_path
- editor
- editor_version
- duration_us

### MediaAsset

Campos mínimos:

- asset_id
- media_type
- file_path
- exists
- duration_us, quando disponível

A existência do arquivo não comprova que
ele seja uma mídia válida.

Metadados encontrados no projeto deverão
ser identificados como informações do editor.

A análise real da mídia será realizada
na TASK-003.

### TimelineTrack

Campos mínimos:

- track_id
- track_type
- segments

### TimelineSegment

Campos mínimos:

- segment_id
- track_id
- asset_id
- source_start_us
- source_duration_us
- timeline_start_us
- timeline_duration_us
- playback_speed

### ProjectSnapshot

Campos mínimos:

- schema_version
- project
- tracks
- media_assets
- detected_features
- compatibility
- warnings

O ProjectSnapshot deverá fornecer uma representação
genérica do projeto, independente dos nomes de
campos utilizados internamente pelo CapCut.

Esses modelos deverão ser reutilizáveis pelas
futuras capacidades de edição.

---

## 12. Etapa 6 — Coordenadas temporais

É fundamental distinguir:

1. Posição no arquivo de mídia original.
2. Posição do segmento na timeline.

Exemplo:

Um vídeo original possui 60 segundos.

O projeto utiliza apenas o intervalo de
10 a 40 segundos desse vídeo.

O segmento está posicionado no início da timeline.

Representação:

    source_start_us = 10000000
    source_duration_us = 30000000

    timeline_start_us = 0
    timeline_duration_us = 30000000

Não confundir o início do segmento na timeline
com o início do conteúdo no arquivo original.

Essa distinção será utilizada na TASK-003
para identificar quais regiões de áudio
devem ser analisadas.

Também será utilizada posteriormente para
calcular e aplicar cortes corretamente.

Validar as unidades temporais com base nas
evidências reais do formato do CapCut.

Não assumir que todos os campos temporais
utilizam a mesma unidade.

---

## 13. Etapa 7 — Identificação de mídias

Implementar a resolução das referências
entre segmentos e arquivos de mídia.

O sistema deverá conseguir responder:

- Qual arquivo está associado ao segmento?
- Onde esse arquivo está localizado?
- O arquivo existe?
- Qual intervalo do arquivo está sendo utilizado?
- Onde esse intervalo está posicionado na timeline?

Tratar:

- Arquivos inexistentes.
- Caminhos inválidos.
- Caminhos com espaços.
- Caracteres Unicode.
- Múltiplos segmentos do mesmo arquivo.
- Referências inconsistentes.

Não copiar, mover ou modificar arquivos.

Não executar análise de áudio nesta atividade.

Não procurar automaticamente mídias ausentes
em todos os diretórios do computador.

---

## 14. Etapa 8 — Compatibilidade básica

O sistema deverá identificar se o projeto
está dentro das condições inicialmente
planejadas para o MVP.

Condições:

- Uma trilha principal de vídeo.
- Um arquivo de vídeo original.
- Um ou mais segmentos simples desse arquivo.
- Velocidade normal de reprodução.
- Áudio incorporado ao vídeo, quando verificável.
- Ausência de efeitos incompatíveis.
- Ausência de transições incompatíveis.
- Ausência de legendas e trilhas adicionais.
- Estrutura de projeto reconhecida.
- Referências de mídia válidas.

Não realizar análise avançada de recursos
ainda não suportados.

Identificar e reportar estruturas desconhecidas.

Diferenciar:

- Projeto localizado.
- Projeto legível.
- Timeline interpretada.
- Projeto potencialmente compatível com o MVP.
- Projeto incompatível.
- Compatibilidade não verificada.

A leitura bem-sucedida não significa que
o projeto já possa ser editado pelo sistema.

A escrita de produção continuará indisponível.

---

## 15. Etapa 9 — Interface CLI

Preservar os comandos existentes:

    video-editor version
    video-editor doctor
    video-editor doctor --json

Implementar:

### Listar projetos

    video-editor projects

Saída JSON:

    video-editor projects --json

### Inspecionar projeto

    video-editor inspect --project "AI_EDITOR_TEST_001"

Seleção alternativa:

    video-editor inspect --project-id "<id>"

    video-editor inspect --project-path "<path>"

Saída estruturada:

    video-editor inspect --project "AI_EDITOR_TEST_001" --json

A saída JSON deverá conter os dados
normalizados do ProjectSnapshot.

Não é necessário criar um comando snapshot
se inspect --json já fornecer essas informações.

### Consultar capacidades

    video-editor capabilities --json

Retornar somente capacidades efetivamente
implementadas e seus respectivos estados.

Exemplo:

    {
      "discover_projects": "AVAILABLE",
      "inspect_project": "AVAILABLE",
      "read_timeline": "AVAILABLE",
      "detect_silence": "NOT_IMPLEMENTED",
      "edit_timeline": "NOT_IMPLEMENTED",
      "live_editing": "NOT_VERIFIED"
    }

Esse comando será útil para futuras
integrações com agentes.

Não implementar um registro complexo
de capacidades nesta atividade.

---

## 16. Etapa 10 — Tratamento de erros

Reutilizar a infraestrutura de erros
e logging já existente.

Utilizar mensagens claras e códigos
de erro consistentes.

Exemplos:

- PROJECT_NOT_FOUND
- PROJECT_AMBIGUOUS
- PROJECT_ACCESS_DENIED
- PROJECT_SCHEMA_UNSUPPORTED
- PROJECT_STATE_INCONSISTENT
- MEDIA_NOT_FOUND
- INVALID_PROJECT_REFERENCE

Exemplo de retorno:

    {
      "status": "error",
      "error_code": "MEDIA_NOT_FOUND",
      "message": "The referenced video file was not found.",
      "project": "AI_EDITOR_TEST_001",
      "operation_id": "<operation-id>"
    }

Registrar detalhes técnicos nos logs.

Não enviar stack traces extensos
ao agente durante operações normais.

Não ocultar falhas.

Não reportar sucesso quando os dados
necessários não puderem ser obtidos.

Garantir que a saída JSON não seja
misturada com mensagens de logging.

---

## 17. Etapa 11 — Atualização do doctor

Atualizar o diagnóstico existente para
refletir as capacidades realmente
implementadas nesta atividade.

Não utilizar apenas a existência de
arquivos Python como prova de que uma
capacidade funciona.

O doctor deverá indicar:

- CapCut detectado.
- Diretório de projetos disponível.
- Leitura de projetos implementada.
- Compatibilidade de leitura.
- Escrita de projetos indisponível.
- Edição live não verificada.

Não executar a suíte de testes
durante o comando doctor.

Não analisar todos os projetos
desnecessariamente.

---

## 18. Segurança essencial

Todas as funcionalidades desta atividade
deverão ser somente leitura.

Garantir:

- Nenhuma alteração de mídias originais.
- Nenhuma alteração de projetos CapCut.
- Nenhuma alteração de arquivos da timeline.
- Nenhum encerramento automático do CapCut.
- Nenhuma escrita em formatos desconhecidos.
- Nenhum envio de dados para serviços externos.
- Nenhum arquivo operacional gravado dentro
  dos diretórios protegidos dos projetos.

Logs e resultados persistidos deverão
permanecer no workspace da aplicação.

O conteúdo dos arquivos do CapCut deverá
ser tratado como dados, nunca como comandos
ou instruções executáveis.

Não implementar um sistema avançado
de segurança nesta atividade.

Implementar as proteções necessárias para
garantir o comportamento somente leitura.

---

## 19. Backup e recuperação

Não implementar um sistema de backup
nesta atividade, pois nenhuma funcionalidade
de produção realizará escrita.

Preservar os backups experimentais
criados anteriormente.

A validação de restauração que ficou
pendente na TASK-001.1 poderá ser
realizada quando implementarmos
a escrita da timeline.

A estratégia futura deverá ser simples:

- Criar uma cópia dos arquivos de estado
  necessários antes da edição.
- Preservar a mídia original.
- Permitir recuperação básica em caso de falha.

Não implementar gerenciamento avançado
de backups ou histórico de versões.

A recuperação deverá ser comprovada antes
de habilitar escrita em projetos reais.

---

## 20. Testes durante o desenvolvimento

Os testes existem exclusivamente para
validar o desenvolvimento.

Não fazem parte da utilização normal
do AI Video Editor.

Não executar testes quando:

- Um usuário solicitar uma edição.
- Um agente chamar uma ferramenta.
- Uma skill for utilizada.
- O MCP executar uma capacidade.
- O usuário solicitar a leitura de um projeto.

Durante esta atividade, testar somente
os comportamentos relevantes.

Cenários essenciais:

1. Localizar um projeto válido.
2. Tratar projeto inexistente.
3. Tratar nomes duplicados.
4. Ler uma timeline válida.
5. Identificar os arquivos de mídia.
6. Identificar mídia inexistente.
7. Interpretar corretamente os timestamps.
8. Tratar formatos desconhecidos.
9. Tratar dados inconsistentes.
10. Confirmar que a leitura não altera arquivos.
11. Validar a saída JSON.
12. Validar os erros mais relevantes.

Corrigir testes antigos que falharem
por causa de configurações específicas
da máquina, quando necessário.

Não realizar uma reestruturação completa
da suíte de testes apenas para aumentar
percentuais de cobertura.

Não estabelecer metas arbitrárias
de cobertura nesta atividade.

Preservar os testes úteis existentes.

---

## 21. Validação funcional

Utilizar os projetos descartáveis
criados durante a TASK-001.1.

Preferencialmente:

- AI_EDITOR_TEST_001
- AI_EDITOR_TEST_001-copy

Executar:

    video-editor projects

    video-editor inspect --project "AI_EDITOR_TEST_001"

    video-editor inspect --project "AI_EDITOR_TEST_001-copy"

    video-editor inspect --project "AI_EDITOR_TEST_001" --json

Comparar os resultados com as
informações registradas no Technical Spike.

Resultados esperados, caso os projetos
permaneçam no estado anteriormente validado:

Projeto original:

- Um segmento.
- Duração aproximada de 98.766666 segundos.

Projeto editado:

- Dois segmentos.
- Duração aproximada de 95.766666 segundos.
- Ambos referenciando a mídia original.
- Coordenadas de origem diferentes.
- Coordenadas de destino contíguas.

Caso os projetos tenham sido alterados
desde a prova de conceito, utilizar
seu estado atual como referência.

Não alterar os projetos para forçar
correspondência com valores anteriores.

Registrar as diferenças encontradas.

---

## 22. Exemplo de resultado esperado

O comando:

    video-editor inspect --project "AI_EDITOR_TEST_001-copy" --json

Deverá produzir uma estrutura semelhante a:

    {
      "status": "success",
      "schema_version": "1.0",
      "project": {
        "project_name": "AI_EDITOR_TEST_001-copy",
        "editor": "capcut",
        "duration_us": 95766666
      },
      "media_assets": [
        {
          "asset_id": "media-001",
          "media_type": "video",
          "file_path": "<local-video-path>",
          "exists": true
        }
      ],
      "tracks": [
        {
          "track_type": "video",
          "segments": [
            {
              "segment_id": "segment-001",
              "asset_id": "media-001",
              "source_start_us": 0,
              "source_duration_us": 5000000,
              "timeline_start_us": 0,
              "timeline_duration_us": 5000000
            },
            {
              "segment_id": "segment-002",
              "asset_id": "media-001",
              "source_start_us": 8000000,
              "source_duration_us": 90766666,
              "timeline_start_us": 5000000,
              "timeline_duration_us": 90766666
            }
          ]
        }
      ],
      "compatibility": {
        "read": "AVAILABLE",
        "write": "NOT_IMPLEMENTED",
        "live": "NOT_VERIFIED"
      },
      "warnings": []
    }

Esse JSON é um exemplo de contrato,
não uma obrigação de reproduzir
identificadores ou caminhos fictícios.

Retornar sempre informações reais.

Manter os resultados compactos e úteis
para futuros agentes.

---

## 23. Critérios de aceitação

A atividade será considerada concluída quando:

- [ ] O sistema localizar projetos existentes.
- [ ] O usuário conseguir selecionar um projeto.
- [ ] Os metadados forem interpretados.
- [ ] A timeline for interpretada.
- [ ] As trilhas forem identificadas.
- [ ] Os segmentos forem identificados.
- [ ] Os arquivos de mídia forem identificados.
- [ ] Os intervalos de origem estiverem corretos.
- [ ] Os intervalos da timeline estiverem corretos.
- [ ] A saída JSON estiver funcional.
- [ ] Erros forem reportados corretamente.
- [ ] Estruturas incompatíveis forem identificadas.
- [ ] Nenhum arquivo original for alterado.
- [ ] Os projetos descartáveis forem
      inspecionados com sucesso.
- [ ] Os testes essenciais de desenvolvimento
      estiverem aprovados.
- [ ] A documentação estiver atualizada.

Não exigir suporte a versões do CapCut
que ainda não foram investigadas.

Não exigir suporte a recursos avançados
fora do escopo do MVP.

---

## 24. Documentação

Atualizar de forma objetiva:

- README.md
- docs/architecture.md
- docs/compatibility.md

Criar:

    docs/research/capcut-project-schema.md

Documentar apenas as informações técnicas
necessárias para compreender o formato
validado e dar continuidade ao desenvolvimento.

Não duplicar documentação existente.

Atualizar o AGENTS.md somente quando
houver uma nova decisão transversal
que realmente precise ser registrada.

Preservar as diretrizes de desenvolvimento
recentemente adicionadas pelo usuário.

Não publicar configurações locais,
caminhos privados ou mídias pessoais.

---

## 25. Relatório de conclusão

Criar:

    docs/tasks/TASK-002-REPORT.md

O relatório deverá ser objetivo e conter:

1. Resumo das funcionalidades implementadas.
2. Arquivos criados ou modificados.
3. Capacidades disponíveis.
4. Resultado da inspeção dos projetos reais
   descartáveis.
5. Exemplo de saída JSON.
6. Testes executados e resultados.
7. Problemas encontrados.
8. Limitações conhecidas.
9. Validações manuais pendentes.
10. Estado final da atividade.

Não gerar relatórios excessivamente extensos.

Registrar detalhes suficientes para
permitir revisão e continuidade.

Não declarar funcionalidades aprovadas
quando não houver evidência de execução.

---

## 26. Ordem de implementação

1. Ler as instruções locais.
2. Inspecionar a implementação existente.
3. Revisar a prova de conceito.
4. Implementar descoberta de projetos.
5. Implementar modelos genéricos.
6. Implementar leitura da timeline.
7. Resolver referências de mídia.
8. Implementar validação básica.
9. Integrar comandos CLI.
10. Executar validações relevantes.
11. Atualizar a documentação.
12. Gerar o relatório final.

Priorizar uma implementação funcional
de ponta a ponta.

Evitar refatorações que não contribuam
diretamente para o objetivo da atividade.

---

## 27. Preparação para TASK-003

Ao finalizar a TASK-002, o motor deverá
conseguir fornecer ao próximo módulo:

- Caminho do arquivo de vídeo original.
- Identificador da mídia.
- Identificador do segmento.
- Início do intervalo utilizado.
- Duração do intervalo utilizado.
- Posição do segmento na timeline.
- Informações de compatibilidade.
- Identificação do projeto.

A TASK-003 utilizará esses dados para
implementar o processamento de áudio
com FFmpeg e FFprobe e detectar silêncios.

Não iniciar essa implementação
automaticamente.

---

END OF TASK-002
