
# TASK-003 — Audio Processing & Silence Detection

## 1. Identificação

- Projeto: AI Video Editor
- Task: TASK-003
- Tipo: Feature Development
- Prioridade: P0
- Plataforma inicial: Windows
- Dependência: TASK-002
- Repositório:
  https://github.com/Lapidatto/capcut-ai-editor
- Baseline auditado:
  5fc41d8134dbe5629da92a33718e86b2e280461d

## 2. Contexto

O AI Video Editor é um motor local e extensível
de automação de edição de vídeos.

A TASK-002 implementou a descoberta, leitura,
inspeção e normalização de projetos do CapCut.

O sistema já consegue identificar projetos,
trilhas, segmentos, arquivos de mídia e suas
respectivas coordenadas temporais.

Nesta atividade, essas informações serão utilizadas
para implementar capacidades reutilizáveis de
processamento e análise de áudio.

A primeira capacidade será a detecção de silêncios.

O processamento deverá ser determinístico e local.

Não utilizar APIs de inteligência artificial para
detecção de silêncio ou processamento de mídia.

## 3. Diretrizes

Ler o AGENTS.md antes de iniciar.

Priorizar:

- Funcionamento real.
- Simplicidade.
- Reutilização de componentes existentes.
- Baixo consumo de tokens.
- Processamento local.
- Resultados estruturados.
- Tratamento objetivo de erros.

Não executar testes durante a utilização normal.

Não estabelecer metas arbitrárias de cobertura.

Executar somente os testes relevantes ao
desenvolvimento desta capacidade.

Não reconstruir os componentes da TASK-002.

## 4. Documentos de referência

Consultar:

- AGENTS.md
- README.md
- docs/architecture.md
- docs/compatibility.md
- docs/contracts/project-snapshot.md
- docs/tasks/TASK-002-REPORT.md
- docs/research/capcut-project-schema.md

Reutilizar os modelos:

- ProjectSnapshot
- MediaAsset
- TimelineSnapshot
- TimelineTrack
- TimelineSegment
- ProjectCompatibility

Consultar a documentação oficial do FFmpeg:

https://ffmpeg.org/ffmpeg-filters.html#silencedetect

https://ffmpeg.org/ffprobe.html

## 5. Objetivo

Implementar uma camada de processamento de áudio
capaz de:

1. Receber um arquivo de mídia.
2. Validar sua existência e disponibilidade.
3. Inspecionar a mídia utilizando FFprobe.
4. Identificar streams de áudio.
5. Identificar duração e características relevantes.
6. Detectar intervalos de silêncio com FFmpeg.
7. Interpretar os resultados da detecção.
8. Relacionar os silêncios aos segmentos existentes.
9. Converter coordenadas de origem para a timeline.
10. Retornar resultados estruturados.

O sistema deverá permitir análise direta de mídia
e análise de projetos existentes do CapCut.

Nenhuma alteração deverá ser aplicada à timeline
nesta atividade.

## 6. Escopo

### Dentro do escopo

- Integração reutilizável com FFmpeg.
- Integração reutilizável com FFprobe.
- Inspeção de arquivos de mídia.
- Identificação de streams de áudio.
- Detecção de silêncios.
- Configuração por profiles.
- Parâmetros personalizados.
- Parsing da saída do FFmpeg.
- Normalização temporal.
- Mapeamento dos resultados para a timeline.
- CLI.
- Saída JSON.
- Logs e tratamento de erros.
- Validação funcional.

### Fora do escopo

- Alteração de projetos CapCut.
- Aplicação de cortes.
- Ripple Delete.
- CutPlanner de edição.
- Renderização.
- Exportação de vídeos.
- Transcrição.
- Whisper.
- Silero VAD.
- Análise semântica de fala.
- Remoção de erros de gravação.
- Servidor MCP.
- Skills.
- Gerenciamento avançado de backups.

Não iniciar a TASK-004 automaticamente.

## 7. Estrutura sugerida

Adicionar somente os componentes necessários.

    src/video_editor/
      audio/
        ffmpeg.py
        ffprobe.py
        silence_detector.py

      core/
        models/
          audio.py

      application/
        analyze_media.py
        analyze_silence.py

      cli/
        main.py

A organização poderá ser ajustada quando necessário.

Não criar classes vazias ou abstrações especulativas.

A camada de áudio não deverá depender diretamente
dos arquivos internos do CapCut.

O caso de uso da aplicação será responsável por
consumir o ProjectSnapshot e coordenar a análise.

## 8. Integração com FFmpeg e FFprobe

Reutilizar a infraestrutura de configuração
existente.

Respeitar:

- FFMPEG_PATH
- FFPROBE_PATH
- config/local.toml
- config/default.toml
- argumentos disponíveis da CLI

Não reinstalar ferramentas que já estejam
disponíveis e funcionando.

Utilizar subprocess com lista de argumentos.

Requisitos:

- shell=False.
- Timeout configurável.
- Tratamento de códigos de saída.
- Suporte a caminhos com espaços.
- Suporte a caracteres Unicode.
- Tratamento de erros de execução.
- Nenhuma alteração dos arquivos originais.
- Nenhuma execução arbitrária de comandos.

Não carregar arquivos inteiros de vídeo em memória.

Evitar captura ilimitada da saída do FFmpeg
durante vídeos longos.

## 9. Inspeção de mídia com FFprobe

Implementar uma capacidade reutilizável
para obter metadados reais da mídia.

Comando de referência:

    ffprobe -v error -show_format -show_streams -of json "video.mp4"

Extrair, quando disponível:

- Duração do arquivo.
- Streams de vídeo.
- Streams de áudio.
- Índices dos streams.
- Codecs.
- Sample rate.
- Número de canais.
- Frame rate.
- Timebase.
- Stream start time.
- Duration por stream.

Diferenciar metadados obtidos do CapCut
dos metadados efetivamente obtidos da mídia.

A existência do arquivo não comprova
que seja uma mídia válida.

O FFprobe deverá realizar essa validação.

Não assumir que todo vídeo possui áudio.

## 10. Seleção do stream de áudio

O MVP trabalha inicialmente com vídeos
contendo áudio incorporado.

Se houver um único stream de áudio válido,
utilizá-lo automaticamente.

Se não houver stream de áudio:

- Reportar MEDIA_AUDIO_NOT_FOUND.
- Não interpretar a ausência de áudio
  como silêncio de toda a mídia.

Se houver múltiplos streams de áudio:

- Permitir seleção explícita do stream.
- Caso não seja possível determinar
  com segurança qual stream utilizar,
  reportar AUDIO_STREAM_AMBIGUOUS.

Não selecionar arbitrariamente entre
streams de áudio diferentes.

Registrar o índice efetivamente utilizado.

Não fazer downmix para mono por padrão.

## 11. Detecção de silêncios

Utilizar o filtro silencedetect do FFmpeg.

Comando conceitual:

    ffmpeg -hide_banner -nostdin -i "video.mp4" -map 0:a:0 -af "silencedetect=noise=-40dB:d=0.6:mono=0" -vn -sn -dn -f null -

Adaptar o stream selecionado conforme
o resultado real do FFprobe.

O comando acima representa a estratégia
de referência, não uma obrigação de
reproduzir exatamente todos os argumentos.

Não utilizar silenceremove nesta atividade.

O objetivo é identificar intervalos,
não gerar um novo arquivo de áudio ou vídeo.

O filtro silencedetect deverá retornar
eventos como:

    silence_start: 5.0

    silence_end: 7.2 | silence_duration: 2.2

Interpretar esses eventos e converter
os resultados para microssegundos inteiros.

## 12. Profiles de detecção

Adicionar configuração de profiles
específicos da capacidade de silêncio.

Profiles iniciais:

### Conservative

- threshold_db: -45
- min_silence_ms: 1000
- padding_before_ms: 200
- padding_after_ms: 200

### Balanced

- threshold_db: -40
- min_silence_ms: 600
- padding_before_ms: 150
- padding_after_ms: 150

### Dynamic

- threshold_db: -35
- min_silence_ms: 400
- padding_before_ms: 100
- padding_after_ms: 100

Profile padrão:

    balanced

Esses parâmetros são valores iniciais
e poderão ser calibrados posteriormente.

O threshold define o limite de amplitude
considerado silêncio.

A duração mínima determina quanto tempo
essa condição deve persistir para que
um evento seja identificado.

Os paddings serão parâmetros utilizados
pelo futuro planejamento dos cortes.

Nesta atividade, não aplicar paddings
aos intervalos brutos de detecção.

Preservar a distinção entre:

- Silêncio detectado.
- Intervalo candidato à remoção.
- Corte efetivamente aplicado.

Somente o primeiro será produzido
nesta atividade.

## 13. Configuração personalizada

Permitir que o usuário ou futuro agente
sobrescreva os parâmetros de um profile.

Exemplo:

    --profile balanced
    --threshold -38
    --min-silence 0.8

Validar:

- Threshold numérico e finito.
- Threshold não positivo em dBFS.
- Duração mínima positiva.
- Paddings não negativos.
- Nome do profile válido.
- Valores dentro de limites suportados.

A configuração personalizada deverá
sobrescrever o profile somente para
a execução atual.

Não modificar automaticamente
os arquivos de configuração.

Não vincular a configuração geral do
AI Video Editor exclusivamente à
remoção de silêncios.

## 14. Parsing da detecção

Criar um parser reutilizável para
os eventos produzidos pelo FFmpeg.

Tratar:

- Silence start.
- Silence end.
- Silence duration.
- Silêncio inicial.
- Silêncio intermediário.
- Silêncio no final do arquivo.
- Arquivos sem silêncios.
- Arquivos completamente silenciosos.
- Saídas incompletas.
- Eventos inconsistentes.
- Falhas do FFmpeg.

Ao encontrar um silêncio sem evento
final explícito, utilizar o limite
verificado do áudio somente quando
a execução tiver terminado com sucesso
e esse limite puder ser estabelecido.

Não interpretar uma falha de processamento
como encerramento válido de um silêncio.

Validar:

- Start >= 0.
- End > start.
- Intervalos dentro do domínio analisado.
- Ordenação temporal.
- Ausência de intervalos inválidos.

Não inventar eventos de silêncio.

## 15. Precisão temporal

Utilizar microssegundos inteiros
nos modelos e resultados internos.

Não utilizar acumulação de floats
para calcular coordenadas temporais.

Utilizar Decimal ou conversão equivalente
quando necessário.

Documentar claramente o domínio dos
timestamps retornados pelo FFmpeg.

Considerar:

- Start time do stream.
- Start time do container.
- Duração efetiva do áudio.
- Timestamps negativos ou deslocados.
- Diferenças entre duração do áudio
  e duração do vídeo.

Não considerar uma região sem stream
de áudio disponível como silêncio
confirmado automaticamente.

Caso não seja possível mapear os
timestamps de maneira confiável,
reportar uma limitação ou bloquear
a análise do projeto.

## 16. Modelos genéricos

Criar modelos tipados para representar
os resultados da análise.

### MediaProbeResult

Campos mínimos:

- media_path
- duration_us
- video_streams
- audio_streams
- warnings

### AudioStream

Campos mínimos:

- stream_index
- codec
- sample_rate
- channels
- duration_us, quando disponível
- start_time_us, quando disponível

### SilenceInterval

Campos mínimos:

- start_us
- end_us
- duration_us

Representa um silêncio detectado
no domínio temporal da mídia.

### TimelineSilenceInterval

Campos mínimos:

- asset_id
- segment_id
- source_start_us
- source_end_us
- timeline_start_us
- timeline_end_us
- duration_us

Representa um silêncio efetivamente
presente em um segmento da timeline.

### SilenceAnalysisResult

Campos mínimos:

- schema_version
- status
- operation_id
- profile
- effective_configuration
- media
- audio_stream
- detected_silences
- total_silence_us
- warnings

Quando a análise for relacionada
a um projeto, incluir:

- project_id
- project_name
- project_fingerprint
- timeline_duration_us
- timeline_silences
- total_timeline_silence_us

Não confundir o total de silêncio
detectado na mídia original com o
total presente na timeline.

## 17. Análise direta de mídia

Implementar a possibilidade de analisar
um arquivo independentemente do CapCut.

Fluxo:

1. Receber o caminho da mídia.
2. Validar o arquivo.
3. Executar FFprobe.
4. Selecionar o stream.
5. Executar FFmpeg.
6. Interpretar os intervalos.
7. Retornar o resultado.

Essa capacidade deverá ser reutilizável
por outros componentes do AI Video Editor.

Não exigir a existência de um projeto
CapCut para analisar um arquivo de mídia.

## 18. Análise de projetos CapCut

Reutilizar o ProjectReader da TASK-002.

Fluxo:

1. Identificar o projeto.
2. Obter ProjectSnapshot.
3. Validar compatibilidade com o MVP.
4. Identificar os segmentos relevantes.
5. Identificar a mídia utilizada.
6. Inspecionar a mídia com FFprobe.
7. Detectar silêncios.
8. Mapear os intervalos para a timeline.
9. Retornar os resultados estruturados.

Não duplicar a lógica de leitura do CapCut.

Não modificar os arquivos do projeto.

A análise deverá preservar o fingerprint
do projeto utilizado como referência.

## 19. Validação dos segmentos

Antes de executar análise relacionada
a um projeto, verificar:

- Existe ao menos um segmento válido.
- Existe uma trilha principal de vídeo.
- O MVP utiliza uma única mídia original.
- Os segmentos referenciam a mídia correta.
- Os intervalos estão dentro da mídia.
- Os intervalos possuem duração positiva.
- A velocidade é conhecida e igual a 1x.
- A duração de origem é coerente
  com a duração na timeline.
- Não existem sobreposições incompatíveis.

Corrigir ou complementar as validações
da TASK-002 somente quando necessário.

Caso uma diferença temporal seja
resultado legítimo de arredondamento,
utilizar tolerância documentada.

Não aceitar diferenças temporais
arbitrárias.

Não assumir ausência de efeitos
desconhecidos como prova de compatibilidade
para futura escrita.

Esta atividade continuará somente leitura.

## 20. Mapeamento mídia para timeline

Esta é uma regra fundamental.

Para segmentos com velocidade 1x:

    timeline_time =
        timeline_start
        + (source_time - source_start)

Exemplo:

Arquivo original:

    0s - 60s

Segmento utilizado:

    source_start = 10s
    source_end = 40s

Posição na timeline:

    timeline_start = 0s
    timeline_end = 30s

Silêncio detectado na mídia:

    15s - 18s

Silêncio correspondente na timeline:

    5s - 8s

Apenas considerar a interseção
entre o silêncio detectado e o
intervalo de origem utilizado.

Exemplo de silêncio parcial:

    silence = 8s - 12s
    segment = 10s - 40s

Interseção:

    source = 10s - 12s
    timeline = 0s - 2s

Silêncios completamente fora
do segmento deverão ser ignorados
no resultado da timeline.

Preservar o identificador do segmento
em cada resultado.

## 21. Múltiplos segmentos

O projeto poderá possuir vários
segmentos do mesmo arquivo original.

Não executar a análise completa da
mesma mídia repetidamente para cada
segmento quando for possível reutilizar
o resultado dentro da mesma operação.

Estratégia inicial aceitável:

1. Analisar cada mídia única uma vez.
2. Armazenar os resultados em memória
   durante a operação.
3. Mapear os resultados para os
   segmentos correspondentes.

Não implementar cache persistente
complexo nesta atividade.

### Atenção aos limites dos segmentos

Preservar os silêncios que cruzam
o início ou final dos segmentos.

Não remover automaticamente intervalos
por ficarem menores após a interseção.

Registrar os intervalos efetivamente
presentes em cada segmento.

Não tratar silêncios de mídia como
cortes automaticamente aprovados.

O planejamento dos cortes será
responsabilidade da próxima atividade.

## 22. Comandos CLI

Preservar os comandos existentes.

Adicionar:

### Inspeção de mídia

    video-editor probe-media --media "video.mp4"

JSON:

    video-editor probe-media --media "video.mp4" --json

### Análise de silêncio em mídia

    video-editor analyze-silence --media "video.mp4"

Com profile:

    video-editor analyze-silence --media "video.mp4" --profile dynamic

### Análise de projeto

    video-editor analyze-silence --project "AI_EDITOR_TEST_001"

Seleção alternativa:

    --project-id
    --project-path

JSON:

    video-editor analyze-silence --project "AI_EDITOR_TEST_001" --profile balanced --json

### Configuração personalizada

    video-editor analyze-silence --project "AI_EDITOR_TEST_001" --threshold -40 --min-silence 0.6

Permitir seleção explícita de stream
quando necessário.

Validar argumentos incompatíveis.

Uma execução deverá receber uma mídia
ou um seletor de projeto.

Não aceitar ambos simultaneamente.

## 23. Resultado estruturado

Exemplo ilustrativo:

    {
      "status": "success",
      "operation": "analyze_silence",
      "project": {
        "name": "AI_EDITOR_TEST_001",
        "fingerprint": "<fingerprint>"
      },
      "profile": "balanced",
      "timeline_duration_us": 30000000,
      "configuration": {
        "threshold_db": -40,
        "min_silence_ms": 600
      },
      "timeline_silences": [
        {
          "segment_id": "segment-001",
          "start_us": 5000000,
          "end_us": 7200000,
          "duration_us": 2200000
        },
        {
          "segment_id": "segment-001",
          "start_us": 18000000,
          "end_us": 19200000,
          "duration_us": 1200000
        }
      ],
      "summary": {
        "silence_count": 2,
        "total_silence_us": 3400000
      },
      "warnings": []
    }

O exemplo representa a semântica
esperada do resultado.

Adotar os nomes de campos consistentes
com os modelos efetivamente implementados.

A saída normal deverá ser compacta.

Não retornar a saída completa do
FFmpeg ao agente.

Detalhes técnicos deverão permanecer
nos logs quando necessário.

## 24. Erros e condições especiais

Reutilizar a infraestrutura existente.

Códigos de referência:

- MEDIA_NOT_FOUND
- MEDIA_INVALID
- MEDIA_AUDIO_NOT_FOUND
- AUDIO_STREAM_AMBIGUOUS
- AUDIO_STREAM_INVALID
- FFMPEG_NOT_AVAILABLE
- FFPROBE_NOT_AVAILABLE
- FFMPEG_EXECUTION_FAILED
- FFPROBE_EXECUTION_FAILED
- AUDIO_ANALYSIS_TIMEOUT
- PROJECT_INCOMPATIBLE
- INVALID_TEMPORAL_RANGE
- UNSUPPORTED_PLAYBACK_SPEED
- AUDIO_TIMESTAMP_UNSUPPORTED
- INVALID_PROFILE

A ausência de silêncios não é um erro.

Retornar sucesso com:

    silence_count = 0

Quando toda a região analisada for
silenciosa, retornar os intervalos
detectados e um warning específico.

Não aplicar qualquer corte.

Não retornar sucesso quando a análise
não tiver sido executada corretamente.

## 25. Logs

Reutilizar o logging existente.

Registrar:

- Operation ID.
- Operação.
- Ferramenta utilizada.
- Profile.
- Duração da análise.
- Quantidade de silêncios.
- Resultado.
- Código de erro, quando aplicável.

Manter logs operacionais em stderr
quando a saída solicitada for JSON.

Não registrar conteúdo integral de áudio.

Não incluir saídas excessivamente
extensas no retorno ao usuário.

## 26. Atualização de capacidades

Atualizar o comando capabilities
para refletir as novas funcionalidades.

Exemplo:

    probe_media: AVAILABLE

    detect_silence: AVAILABLE

    analyze_project_silence: AVAILABLE

    remove_intervals: NOT_IMPLEMENTED

    write_project: NOT_IMPLEMENTED

    live_editing: NOT_VERIFIED

Diferenciar capacidade implementada
de disponibilidade real das ferramentas
necessárias à sua execução.

Não declarar edição disponível.

Atualizar doctor somente quando
necessário para refletir as novas
dependências e capacidades reais.

## 27. Segurança

Todas as operações serão somente leitura.

Garantir:

- Nenhuma alteração na mídia original.
- Nenhuma alteração nos projetos CapCut.
- Nenhum encerramento de processos.
- Nenhuma transferência externa de mídia.
- Nenhuma execução de comandos provenientes
  dos arquivos do projeto.
- Nenhuma escrita dentro dos projetos.

Não é necessário criar backup nesta
atividade porque nenhuma alteração
será aplicada aos projetos.

Manter o processamento local.

Nenhuma chamada a LLM deverá ser necessária
para executar a análise.

## 28. Testes essenciais

Executar testes durante o desenvolvimento.

Priorizar os seguintes comportamentos:

1. Inspeção de uma mídia válida.
2. Mídia inexistente.
3. Vídeo sem áudio.
4. Seleção do stream correto.
5. Silêncio inicial.
6. Silêncio intermediário.
7. Silêncio final.
8. Áudio sem silêncio.
9. Áudio completamente silencioso.
10. Pausas menores que a duração mínima.
11. Parsing de eventos do FFmpeg.
12. Mapeamento de mídia para timeline.
13. Segmentos previamente cortados.
14. Silêncios parcialmente dentro do segmento.
15. Silêncios fora dos segmentos.
16. Falhas das ferramentas.
17. Saída JSON.
18. Preservação dos arquivos originais.

Não estabelecer percentual obrigatório
de cobertura.

Não criar uma matriz excessiva de testes.

Não executar pytest, Ruff ou Mypy
durante a utilização normal do sistema.

## 29. Validação funcional

Criar ou utilizar mídia sintética
no workspace.

Exemplo:

    0s - 5s: áudio
    5s - 7s: silêncio
    7s - 12s: áudio
    12s - 12.3s: silêncio
    12.3s - 17s: áudio
    17s - 20s: silêncio

Executar análise com profile balanced.

Resultado esperado:

- Silêncio aproximado de 5s a 7s.
- Pausa de 0.3s ignorada.
- Silêncio aproximado de 17s a 20s.

Considerar tolerância decorrente
de codec, sample rate e precisão
dos timestamps.

Validar também com os projetos
descartáveis existentes:

    AI_EDITOR_TEST_001

    AI_EDITOR_TEST_001-copy

Comparar a detecção na mídia original
com os resultados mapeados para
cada timeline.

Confirmar que regiões já removidas
não são incluídas nos resultados
da timeline.

Utilizar fala real autorizada quando
disponível para verificar a utilidade
dos profiles iniciais.

Não confundir testes sintéticos com
comprovação de qualidade editorial.

Registrar possíveis falsos positivos
em fala baixa e falsos negativos em
ambientes com ruído.

## 30. Critérios de aceitação

- [ ] FFprobe inspeciona mídias reais.
- [ ] FFmpeg detecta silêncios.
- [ ] Streams de áudio são identificados.
- [ ] Profiles funcionam corretamente.
- [ ] Parâmetros personalizados funcionam.
- [ ] Intervalos são normalizados.
- [ ] Coordenadas da mídia e timeline
      permanecem distintas.
- [ ] Silêncios são mapeados corretamente.
- [ ] Segmentos previamente cortados
      são tratados corretamente.
- [ ] Ausência de áudio é reportada.
- [ ] Ausência de silêncio é tratada
      como resultado válido.
- [ ] Erros são reportados objetivamente.
- [ ] Saída JSON funciona.
- [ ] Nenhum projeto é alterado.
- [ ] Nenhuma mídia original é alterada.
- [ ] Testes relevantes estão aprovados.
- [ ] Validação com mídia real ou
      sintética foi realizada.

## 31. Documentação

Atualizar objetivamente:

- README.md
- docs/architecture.md
- docs/compatibility.md

Documentar:

- Comandos disponíveis.
- Profiles.
- Parâmetros configuráveis.
- Limitações da detecção por amplitude.
- Coordenadas temporais.
- Contrato do resultado.
- Dependências externas.

Não gerar documentação excessiva.

Não duplicar informações já existentes.

## 32. Relatório final

Criar:

    docs/tasks/TASK-003-REPORT.md

Incluir:

1. Funcionalidades implementadas.
2. Arquivos criados e modificados.
3. Comandos disponíveis.
4. Profiles implementados.
5. Resultados da análise sintética.
6. Resultados da análise dos projetos.
7. Exemplo real de saída JSON.
8. Testes relevantes e resultados.
9. Limitações encontradas.
10. Problemas pendentes.
11. Status final.

Registrar resultados reais.

Não declarar funcionalidades validadas
quando não tiverem sido executadas.

## 33. Resultado esperado

Ao concluir esta atividade, deverá
ser possível executar:

    video-editor analyze-silence --project "AI_EDITOR_TEST_001" --profile balanced --json

O sistema deverá:

1. Identificar o projeto.
2. Ler sua timeline.
3. Identificar o arquivo de vídeo.
4. Inspecionar seu áudio.
5. Detectar os silêncios.
6. Converter os intervalos para a timeline.
7. Retornar os resultados.

Nenhuma alteração deverá ser aplicada.

Esses resultados serão utilizados
na TASK-004 para implementar as
operações de edição da timeline.

Não iniciar a TASK-004 automaticamente.

---

END OF TASK-003
