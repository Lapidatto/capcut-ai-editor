# TASK-004.1 — Relatório de validação final

## Status

Correções implementadas e writer exercitado em duas cópias descartáveis reconhecidas
pelo CapCut. A cópia de corte único abriu no CapCut 9.9.0.4252 e mostrou a duração
esperada. A validação manual de reprodução, áudio/vídeo e persistência ainda depende
do usuário; portanto, `write_project` e `remove_intervals` continuam `NOT_VERIFIED`.
TASK-005 não foi iniciada.

## Correções

- **FIX-001 — padding:** o planner agora inicia a remoção em `silence_start + after`
  e termina em `silence_end - before`, mantendo as exceções de silêncio no começo
  e no fim da timeline. Teste assimétrico confirmou 10,1–14,7 s antes da
  quantização.
- **FIX-002 — dry-run:** a busca de journal pendente é separada da recuperação.
  Um dry-run com journal interrompido retorna `RECOVERY_REQUIRED`, sem alterar
  journal, projeto ou backup. Recuperação ocorre apenas sob uma operação com
  escrita permitida e sob o bloqueio do projeto.
- **FIX-003 — concorrência:** um bloqueio de faixa de bytes do Windows, indexado
  pelo ID do projeto e guardado no workspace, serializa escrita/recuperação. O
  sistema operacional libera o bloqueio quando o processo termina inesperadamente.
  Tentativas concorrentes recebem `PROJECT_EDIT_IN_PROGRESS`.
- **FIX-004 — precisão temporal:** FFprobe fornece frame rate real e médio,
  timebase, duração e contagem. Para edição, FFprobe enumera os timestamps de
  apresentação dos frames; todos precisam avançar pelo mesmo passo positivo e
  esse passo precisa corresponder exatamente ao frame rate declarado e ao
  timebase. Taxas divergentes, dados ausentes, saída acima do limite ou timeout
  bloqueiam o planejamento/escrita. A mídia usada na validação passou a checagem:
  30 fps, timebase `1/600`, passo verificado de 20 unidades.
- **Proteções adicionais:** os hashes dos JSONs são capturados antes da leitura
  que gera os conteúdos e comparados após a leitura e imediatamente antes da
  substituição. A identidade da mídia é revalidada no planejamento e após a
  escrita. Backup e transação são verificados dentro do workspace e contra
  sobreposição com a pasta do projeto. O CutPlan guarda o caminho exato do draft:
  a função “Duplicar” do CapCut manteve o mesmo ID e nome interno nas cópias,
  tornando seleção apenas por ID ambígua.

## Validações automatizadas

Comandos relevantes executados no Python gerenciado 3.12.16 do workspace:

- `pytest tests/unit/test_cut_planner.py tests/unit/test_audio_silence.py tests/unit/test_capcut_runtime.py tests/unit/test_capcut_writer_safety.py tests/unit/test_doctor.py tests/unit/test_cli.py -q` — **52 testes aprovados**.
- `ruff check src` e nos seis módulos de teste relevantes — **aprovado**.
- `ruff format --check src` e nos seis módulos de teste relevantes — **51 arquivos formatados**.
- `mypy src` — **45 arquivos sem erros**.
- Teste multiprocesso confirmou que uma segunda operação no mesmo projeto é bloqueada e que o bloqueio é liberado após concluir.
- Teste de recuperação interrompida confirmou que o dry-run mantém hashes idênticos do journal e do projeto e não cria backup.

O comando `uv` não está no PATH desta sessão e o ambiente `.venv` aponta para um
interpretador base que não existe aqui. As validações foram executadas com o
Python gerenciado 3.12.16 e as dependências de desenvolvimento já instaladas.

## Validação real em cópias descartáveis

Foram criadas pelo próprio CapCut, a partir de um draft descartável existente,
duas cópias reconhecidas pelo aplicativo:

1. `AI_EDITOR_TEST_TASK004_VALIDATION`: corte explícito 5–8 s. Writer retornou
   `SUCCESS`; duração de 98.766666 para 95.766666 s; um intervalo; um segmento
   original para dois segmentos; início do segundo segmento em 5 s. O writer
   fez leitura de retorno e validação estrutural.
2. `AI_EDITOR_TEST_TASK004_SILENCE_VALIDATION`: análise encontrou seis silêncios
   na mídia e quatro interseções com a timeline. O plano, com padding assimétrico
   de 0,3 s antes e 0,1 s depois, removeu quatro intervalos:
   `0–1.966666`, `14.166667–15.066666`, `15.533334–18.033333` e
   `25.933334–26.133333` s. O writer retornou `SUCCESS`; duração final de
   93.200003 s; quatro cortes; um segmento para quatro segmentos. As regiões
   removidas vêm dos silêncios mapeados, com as margens preservadas e limites
   quantizados para dentro. A coerência editorial perceptiva requer revisão
   humana.

A primeira tentativa de gravação no draft nativo foi recusada pelo Windows por
   estar fora da área de escrita normal do workspace. O writer reverteu e
   verificou o estado original; a execução seguinte, com a permissão do sistema
   para a cópia descartável autorizada, concluiu com `SUCCESS`. Nenhum projeto
   de produção ou arquivo de mídia foi escrito.

O CapCut foi aberto com `AI_EDITOR_TEST_TASK004_VALIDATION`. A tela do editor
mostrou duração `00:01:35:23`, frame rate `30.00 fps`, o vídeo carregado e o
cursor posicionado em `00:00:05:00`, na junção planejada. Isso comprova abertura
e leitura pelo editor, mas ainda não comprova reprodução contínua, sincronia
perceptiva, salvamento ou persistência após reabrir. A cópia com múltiplos cortes
continua pendente de abertura manual no CapCut.

Não foi feita medição objetiva da defasagem entre áudio e vídeo. A sincronização
perceptiva é a verificação manual solicitada abaixo; nenhuma das duas foi
declarada aprovada neste relatório.

## Compatibilidade e limites

`docs/compatibility.md`, `README.md`, o relatório de capabilities e o doctor
permanecem explícitos sobre o estado `NOT_VERIFIED` até a revisão manual e a
persistência serem confirmadas. A única versão-alvo exercitada é o build instalado
9.9.0.4252. O writer permanece restrito ao schema observado, uma trilha de vídeo,
uma mídia local com áudio embutido, velocidade 1x e recursos temporais constantes
verificados. Live editing permanece `NOT_VERIFIED`.

A verificação quadro a quadro é deliberadamente conservadora e pode levar mais
tempo em mídia 4K; se os timestamps não couberem no limite configurado ou a
inspeção exceder o timeout, a edição é bloqueada. Não foi implementado suporte a
VFR. Silencedetect continua sendo um detector de amplitude e não determina por si
só se a remoção é editorialmente desejável.

## Arquivos alterados

- Modelos e planner: `src/video_editor/core/models/audio.py`,
  `src/video_editor/core/models/editing.py`, `src/video_editor/editing/cut_planner.py`.
- FFprobe e aplicação: `src/video_editor/audio/ffprobe.py`,
  `src/video_editor/application/plan_edit.py`.
- Writer e erros: `src/video_editor/integrations/capcut/writer.py`,
  `src/video_editor/core/errors.py`, `src/video_editor/cli/main.py`.
- Capabilities/doctor: `src/video_editor/integrations/capcut/compatibility.py`,
  `src/video_editor/application/doctor.py`.
- Testes: `tests/unit/test_cut_planner.py`, `tests/unit/test_audio_silence.py`,
  `tests/unit/test_capcut_runtime.py`, `tests/unit/test_capcut_writer_safety.py`.
- Documentação: `README.md`, `docs/compatibility.md` e este relatório.

## Próxima ação manual

No CapCut que já está aberto, confirme primeiro `AI_EDITOR_TEST_TASK004_VALIDATION`:

1. Confira `00:01:35:23` e a presença de dois segmentos editáveis na única trilha.
2. Reproduza alguns segundos antes e depois de `00:00:05:00`; confirme que a
   imagem continua sem congelar ou saltar para uma região errada.
3. Ouça o áudio atravessando a junção e avalie a sincronização perceptiva com a
   imagem. Esta tarefa não mediu objetivamente o deslocamento em milissegundos.
4. Salve o projeto, feche-o pelo CapCut, reabra o mesmo draft e confirme duração
   e corte persistidos.
5. Abra `AI_EDITOR_TEST_TASK004_SILENCE_VALIDATION`, confira os quatro segmentos,
   reproduza as junções e avalie se os cortes derivados de silêncio são
   editorialmente aceitáveis. Salvar/reabrir este segundo draft é opcional para a
   validação de persistência, mas importante se você observar qualquer aviso.

Depois da confirmação, a documentação de compatibilidade poderá ser promovida
somente para este build, schema e conjunto de condições. Não execute a TASK-005.
