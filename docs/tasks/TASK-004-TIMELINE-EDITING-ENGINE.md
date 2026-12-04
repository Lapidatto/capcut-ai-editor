
# TASK-004 — Timeline Editing Engine

## 1. Identificação

- Projeto: AI Video Editor
- Task: TASK-004
- Tipo: Feature Development
- Prioridade: P0
- Plataforma: Windows
- Editor: CapCut Desktop
- Dependência: TASK-003
- Repositório:
  https://github.com/Lapidatto/capcut-ai-editor
- Baseline auditado:
  67769e2f248e3b514ed78cabe2398dd0456abad7

## 2. Contexto

O AI Video Editor é um motor local, genérico
e extensível de automação de edição de vídeos.

As atividades anteriores entregaram:

- TASK-001: fundação do projeto.
- TASK-001.1: prova de conceito CapCut.
- TASK-002: descoberta e leitura de projetos.
- TASK-003: processamento de áudio e detecção
  de silêncios com FFmpeg.

O sistema já consegue:

- Identificar projetos existentes.
- Ler a timeline.
- Identificar mídias e segmentos.
- Inspecionar streams.
- Detectar silêncios.
- Mapear silêncios para a timeline.
- Retornar resultados estruturados.

A TASK-004 deverá implementar a capacidade
genérica de transformar e persistir a timeline.

Não desenvolver um motor exclusivo de remoção
de silêncios.

O motor deverá aceitar intervalos temporais
válidos independentemente da razão pela qual
foram selecionados.

Futuramente, diferentes skills utilizarão
essa mesma capacidade.

## 3. Diretrizes

Ler o AGENTS.md antes de iniciar.

Priorizar:

- Funcionamento real.
- Simplicidade.
- Reutilização.
- Segurança essencial.
- Processamento local.
- Baixo consumo de tokens.
- Tratamento objetivo de erros.

Não reconstruir componentes existentes.

Não executar testes durante a utilização
normal da ferramenta.

Não perseguir percentuais arbitrários
de cobertura.

Não criar abstrações sem utilização concreta.

Não utilizar LLM para cálculos temporais,
transformações ou persistência da timeline.

## 4. Documentos de referência

Consultar:

- AGENTS.md
- README.md
- docs/architecture.md
- docs/compatibility.md
- docs/contracts/project-snapshot.md
- docs/research/capcut-project-schema.md
- docs/research/capcut-integration-spike.md
- docs/tasks/TASK-001.1-REPORT.md
- docs/tasks/TASK-002-REPORT.md
- docs/tasks/TASK-003-REPORT.md

Consultar os artefatos locais existentes:

    workspace/experiments/capcut-poc/

Especialmente:

- Script experimental de edição.
- Arquivos antes e depois do corte.
- Manifests.
- Backups.
- Evidências de restauração.
- Arquivos de timeline modificados.

Esses artefatos foram excluídos do GitHub
intencionalmente.

Não repetir pesquisas já concluídas quando
as evidências existentes forem suficientes.

## 5. Objetivo

Implementar uma camada reutilizável capaz de:

1. Receber intervalos temporais de remoção.
2. Validar os intervalos.
3. Criar um plano de edição.
4. Identificar segmentos afetados.
5. Dividir segmentos quando necessário.
6. Remover intervalos selecionados.
7. Reposicionar segmentos restantes.
8. Atualizar a duração da timeline.
9. Persistir alterações no CapCut.
10. Validar o resultado.
11. Recuperar o projeto em caso de falha.
12. Retornar resultados estruturados.

O resultado deverá ser um projeto existente
do CapCut com a timeline efetivamente editada.

Os segmentos deverão continuar editáveis.

Não gerar um vídeo renderizado como substituto
da edição do projeto.

## 6. Escopo

### Dentro do escopo

- Modelos de intervalos temporais.
- Plano genérico de edição.
- Validação dos intervalos.
- Aplicação de paddings aos silêncios.
- Divisão de segmentos.
- Remoção de intervalos.
- Ripple Delete.
- Transformação determinística da timeline.
- CapCut Writer.
- Backup mínimo.
- Recuperação básica.
- Validação pós-escrita.
- CLI.
- Dry-run.
- Logs e resultados JSON.
- Validação real no CapCut Desktop.

### Fora do escopo

- Workflow automático completo de silêncio.
- MCP.
- Skills.
- Edição live.
- Renderização e exportação de vídeos.
- Geração de legendas.
- Remoção semântica de fala.
- Edição avançada de múltiplas trilhas.
- Gerenciamento avançado de backups.
- Interface gráfica.
- Outros editores de vídeo.

A TASK-005 integrará automaticamente
a detecção de silêncios e o motor de edição.

## 7. Estrutura sugerida

Adicionar somente os componentes necessários.

    src/video_editor/
      editing/
        intervals.py
        cut_planner.py
        timeline_transformer.py

      core/
        models/
          editing.py

      application/
        plan_edit.py
        apply_edit.py

      integrations/
        capcut/
          writer.py

      services/
        backup.py

      cli/
        main.py

A organização poderá ser ajustada conforme
a implementação existente.

Manter a separação entre:

- Cálculo da edição.
- Transformação da timeline.
- Persistência específica do CapCut.

O cálculo dos cortes não deverá depender
dos campos internos do CapCut.

## 8. Modelos de edição

Criar modelos genéricos e tipados.

### RemoveInterval

Campos mínimos:

- start_us
- end_us
- duration_us
- reason, quando disponível

Os intervalos de remoção deverão utilizar
as coordenadas da timeline original,
antes da aplicação de qualquer corte.

### KeepSegment

Campos mínimos:

- original_segment_id
- asset_id
- source_start_us
- source_duration_us
- timeline_start_us
- timeline_duration_us

### CutPlan

Campos mínimos:

- schema_version
- plan_id
- project_id
- project_fingerprint
- original_duration_us
- expected_duration_us
- total_removed_us
- remove_intervals
- keep_segments
- media_identity
- warnings

Quando derivado da detecção de silêncios,
registrar também:

- profile
- effective_configuration
- analysis_operation_id

O CutPlan deverá ser independente
do formato interno do CapCut.

Utilizar microssegundos inteiros.

## 9. Intervalos genéricos de remoção

O motor deverá aceitar intervalos explícitos.

Exemplo:

    5s - 8s
    15s - 18s
    24s - 26s

Esses intervalos poderão representar:

- Silêncios.
- Erros de gravação.
- Repetições.
- Trechos indesejados.
- Solicitações específicas do usuário.

O motivo da remoção não deverá modificar
o comportamento matemático do motor.

Validar:

- Início não negativo.
- Fim maior que o início.
- Intervalos dentro da timeline.
- Coordenadas válidas.
- Projeto não vazio.

Normalizar intervalos sobrepostos
ou adjacentes.

Não unir intervalos separados por conteúdo
que não foi autorizado para remoção.

Não interpretar automaticamente gaps
existentes como intervalos de silêncio.

Para o MVP, bloquear timelines que possuam
gaps ou sobreposições cuja transformação
não tenha sido validada.

## 10. Planejamento de cortes de silêncio

Reutilizar o SilenceAnalysisResult
implementado na TASK-003.

Utilizar os intervalos mapeados:

    timeline_silences

Não utilizar diretamente os silêncios
do arquivo original como coordenadas
de remoção da timeline.

A aplicação de paddings transforma
um silêncio detectado em um intervalo
candidato à remoção.

Não modificar os resultados brutos
da detecção.

### Silêncio interno

Exemplo:

    silence_start = 8s
    silence_end = 11s

    padding_after = 0.15s
    padding_before = 0.15s

Resultado:

    remove_start = 8.15s
    remove_end = 10.85s

Preservar uma margem após a fala anterior
e antes da fala seguinte.

### Silêncio inicial

Se o silêncio começa no início efetivo
da timeline, não exigir margem antes
do primeiro instante.

Preservar somente a margem necessária
antes do conteúdo seguinte.

### Silêncio final

Se o silêncio termina no final efetivo
da timeline, não exigir margem após
o último instante.

Preservar a margem após o conteúdo anterior.

### Limites entre segmentos

Não confundir o início de um segmento
com o início da timeline inteira.

Não confundir o final de um segmento
com o final da timeline inteira.

Quando silêncios atravessarem segmentos
adjacentes, considerar a continuidade
temporal efetivamente comprovada.

Não remover conteúdo falado existente
entre intervalos.

Se a aplicação dos paddings produzir
um intervalo vazio, descartá-lo.

## 11. Precisão temporal e frames

A representação interna continuará
utilizando microssegundos inteiros.

Entretanto, o CapCut pode exigir cortes
compatíveis com os limites dos frames.

Investigar e reutilizar as evidências
da prova de conceito.

Considerar:

- Frame rate da timeline.
- Frame rate da mídia.
- Timebase.
- Arredondamento.
- Limites dos segmentos.
- Diferenças entre duração de áudio
  e duração de vídeo.

Não assumir que 30 fps corresponde
a exatamente 33.333 microssegundos
por frame em todos os cálculos.

Utilizar aritmética racional ou Decimal
quando necessário.

A quantização de um intervalo de silêncio
não deverá ampliar o corte sobre regiões
não autorizadas para remoção.

Quando necessário, alinhar o início
para dentro do intervalo removível
e o fim para dentro desse mesmo intervalo.

Se o intervalo não puder ser representado
com segurança, descartá-lo ou retornar
um erro objetivo.

Não utilizar as tolerâncias do detector
de áudio como autorização para expandir
um corte.

Bloquear mídias ou timelines cuja relação
temporal não possa ser determinada
de maneira confiável.

## 12. Transformação da timeline

Implementar uma função determinística
que receba:

- ProjectSnapshot.
- Intervalos normalizados de remoção.

E retorne:

- Segmentos preservados.
- Novas posições na timeline.
- Duração esperada.
- Intervalos efetivamente removíveis.

Exemplo:

    Original:
        source 0s - 30s
        target 0s - 30s

    Remove:
        8s - 11s
        20s - 25s

    Keep 1:
        source 0s - 8s
        target 0s - 8s

    Keep 2:
        source 11s - 20s
        target 8s - 17s

    Keep 3:
        source 25s - 30s
        target 17s - 22s

    Final duration:
        22s

Este exemplo utiliza intervalos explícitos,
sem aplicação de paddings.

A transformação deverá utilizar
as coordenadas originais dos cortes.

Evitar aplicar sucessivos deslocamentos
sobre coordenadas já modificadas.

Preferir reconstruir a lista final
de segmentos preservados.

## 13. Segmentos previamente editados

O projeto poderá possuir múltiplos
segmentos do mesmo arquivo original.

Exemplo:

    Segment A:
        source 10s - 20s
        target 0s - 10s

    Segment B:
        source 35s - 50s
        target 10s - 25s

Remover:

    target 12s - 15s

O intervalo corresponde à mídia original:

    source 37s - 40s

A transformação deverá preservar
o mapeamento correto.

Não reiniciar as coordenadas de origem
como se cada segmento começasse
no início do arquivo de mídia.

Suportar cortes que afetem:

- Início de um segmento.
- Final de um segmento.
- Meio de um segmento.
- Segmento completo.
- Múltiplos segmentos adjacentes.

## 14. Regras de negócio

### RN-001 — Mídia original

Nunca modificar, recodificar ou excluir
o arquivo de mídia original.

### RN-002 — Coordenadas

Todos os intervalos de remoção deverão
utilizar coordenadas da timeline original.

### RN-003 — Ripple Delete

Após a remoção, os segmentos restantes
deverão ser reposicionados corretamente.

### RN-004 — Identificadores

Novos segmentos deverão possuir
identificadores válidos e únicos.

Preservar identificadores existentes
quando isso for compatível com o formato.

### RN-005 — Referências

Segmentos resultantes deverão continuar
referenciando o material original.

### RN-006 — Timeline vazia

Não permitir que uma operação remova
todo o conteúdo da timeline.

### RN-007 — Nenhum corte

Se nenhum intervalo válido permanecer,
retornar NO_CHANGES.

Não modificar arquivos do projeto.

Não criar backup desnecessário.

### RN-008 — Limites

Não criar segmentos com duração
negativa, nula ou não representável.

Não eliminar pequenos trechos de fala
apenas para simplificar a transformação.

### RN-009 — Estado do projeto

Não aplicar um plano calculado sobre
uma versão desatualizada do projeto.

### RN-010 — Compatibilidade

Não editar estruturas que ainda
não tenham sido suficientemente compreendidas.

### RN-011 — Remoção excessiva

Adotar inicialmente um limite de segurança
de 70% da duração original por operação.

Tornar esse limite configurável dentro
de valores seguros.

Reportar REMOVAL_LIMIT_EXCEEDED quando
uma operação ultrapassar o limite.

A proibição de timeline vazia permanece
obrigatória independentemente do limite.

## 15. Compatibilidade de escrita

O escopo inicial deverá permanecer
restrito ao cenário suportado pelo MVP:

- Schema CapCut conhecido.
- Versão/build com evidência de compatibilidade.
- Uma trilha principal de vídeo.
- Uma mídia original.
- Um ou mais segmentos simples.
- Velocidade conhecida e igual a 1x.
- Áudio incorporado.
- Nenhuma referência de mídia ausente.
- Nenhum efeito incompatível.
- Nenhuma transição incompatível.
- Nenhuma legenda ou trilha adicional.
- Timeline temporalmente consistente.

O estado PRELIMINARILY_ELIGIBLE da leitura
não é suficiente para autorizar escrita.

Realizar uma validação específica
para a operação de edição.

### Keyframes

A TASK-003 identificou metadados de
keyframes nos projetos descartáveis.

Investigar se esses campos representam:

- Estruturas padrão do CapCut.
- Metadados vazios ou inativos.
- Keyframes efetivamente utilizados.

Não bloquear indiscriminadamente
um projeto apenas pela existência
de campos padrão.

Entretanto, keyframes ativos ou
desconhecidos que possam ser afetados
pelos cortes deverão bloquear a escrita
até que sua semântica seja compreendida.

Aplicar o mesmo princípio a velocidade,
animações, volume e outras propriedades
dependentes de tempo.

## 16. Implementação do CapCut Writer

Reutilizar os conhecimentos obtidos
na prova de conceito da TASK-001.1.

Consultar o script experimental local.

O writer deverá transformar o CutPlan
em alterações específicas do formato
CapCut validado.

Arquivos observados anteriormente:

    draft_content.json

    Timelines/<timeline-id>/draft_content.json

    draft_meta_info.json

Confirmar os campos efetivamente
modificados pelo experimento.

Não assumir que esses arquivos
são suficientes para versões diferentes.

Atualizar de forma consistente:

- Segmentos.
- Intervalos de origem.
- Intervalos de destino.
- Duração da timeline.
- Metadados de duração.
- Identificadores necessários.
- Referências de materiais.
- Estruturas espelhadas.

Preservar:

- Identidade do projeto.
- Nome.
- Configurações de resolução.
- Frame rate.
- Referências originais de mídia.
- Propriedades compatíveis dos segmentos.
- Campos não relacionados à edição.

Não reconstruir completamente o JSON
descartando propriedades desconhecidas.

Não criar novos projetos como
comportamento padrão.

O resultado deverá permanecer
no projeto explicitamente selecionado.

## 17. CapCut aberto ou fechado

Manter a estratégia open_if_supported
decidida no planejamento inicial.

Como atualmente somente a edição
offline foi demonstrada:

- CapCut fechado: avaliar a possibilidade
  de escrita após as demais validações.
- CapCut aberto: bloquear escrita direta.
- Estado do processo desconhecido:
  bloquear escrita.

Não encerrar automaticamente o CapCut.

Não tentar contornar locks.

Não permitir que uma configuração
autorize escrita direta em projeto aberto.

Edição live continua NOT_VERIFIED.

Não implementar integração live
nesta atividade.

## 18. Fingerprint e identidade da mídia

Reutilizar a infraestrutura existente.

O plano deverá registrar o estado
do projeto utilizado durante o cálculo.

Antes da escrita:

1. Ler novamente o projeto.
2. Confirmar sua identidade.
3. Comparar o fingerprint.
4. Confirmar os segmentos.
5. Confirmar as referências da mídia.
6. Confirmar a identidade da mídia.
7. Verificar se CapCut permanece fechado.

Para a identidade da mídia,
utilizar informações apropriadas como:

- Caminho canônico.
- Tamanho.
- Data de modificação.

Durante validações de desenvolvimento,
utilizar SHA-256 quando necessário
para comprovar preservação.

Não exigir hashing de vídeos grandes
em todas as operações normais se isso
não for necessário para a segurança.

Utilizar também hashes brutos dos arquivos
do projeto que serão alterados.

O fingerprint semântico atual exclui
campos voláteis e não substitui
uma verificação exata pré-escrita.

Caso o estado tenha mudado, bloquear
a operação e solicitar novo planejamento.

## 19. Backup mínimo

Implementar uma estratégia simples.

Antes de modificar um projeto:

1. Identificar os arquivos necessários
   para recuperar seu estado.
2. Criar uma cópia verificável.
3. Registrar os caminhos e hashes.
4. Confirmar a integridade do backup.
5. Prosseguir somente após sucesso.

A prova de conceito já demonstrou
a possibilidade de restaurar
o projeto descartável.

Reutilizar essa estratégia.

O backup deverá ser armazenado
no workspace da aplicação.

Não copiar os arquivos originais
de vídeo e áudio.

Não implementar:

- Histórico avançado de versões.
- Interface de backup.
- Banco de dados.
- Política complexa de retenção.

Se o backup falhar, não editar o projeto.

## 20. Escrita segura e recuperação

A edição envolve múltiplos arquivos
do CapCut.

Portanto, uma falha parcial poderá
deixar a timeline inconsistente.

Procedimento mínimo:

1. Gerar os conteúdos modificados
   em uma área temporária.
2. Validar todos os conteúdos.
3. Criar backup verificável.
4. Confirmar novamente o estado original.
5. Confirmar que CapCut permanece fechado.
6. Registrar o início da operação de escrita.
7. Substituir os arquivos necessários.
8. Validar o resultado.
9. Registrar a conclusão.

Utilizar substituição atômica por arquivo
quando tecnicamente aplicável.

Não considerar múltiplas substituições
uma transação atômica única.

Manter um registro simples e persistente
dos arquivos envolvidos e dos arquivos
efetivamente substituídos.

Se houver falha:

- Interromper novas escritas.
- Verificar se a recuperação é segura.
- Restaurar o estado anterior quando possível.
- Validar os arquivos recuperados.
- Informar o resultado.

Não sobrescrever alterações externas
ocorridas após o início da operação.

Se a recuperação não puder ser realizada
com segurança, retornar RECOVERY_REQUIRED
e preservar os arquivos de backup.

Detectar operações interrompidas antes
de iniciar novas escritas no mesmo projeto.

Não implementar um framework complexo
de gerenciamento de transações.

## 21. Validação pós-edição

Reutilizar o ProjectReader existente.

Após a escrita, verificar:

- Projeto continua legível.
- Schema continua reconhecido.
- Arquivos espelhados consistentes.
- Identidade original preservada.
- Duração final esperada.
- Quantidade esperada de segmentos.
- Identificadores válidos.
- Referências de mídia válidas.
- Intervalos dentro dos limites.
- Ausência de sobreposições indevidas.
- Ausência de gaps produzidos pelos cortes.
- Mídia original preservada.

Caso a validação falhe, iniciar
o procedimento seguro de recuperação.

Diferenciar:

- Validação estrutural do projeto.
- Validação de abertura no CapCut.
- Validação de reprodução.

A validação estrutural pode ser
executada automaticamente em runtime.

A validação manual no editor será
realizada durante o desenvolvimento.

Não exigir abertura ou reprodução manual
de todos os projetos durante o uso normal.

## 22. CLI

Preservar os comandos existentes.

Implementar uma interface simples
para planejamento e aplicação de cortes.

### Planejar cortes explícitos

    video-editor plan-cuts \
      --project "AI_EDITOR_TEST_001" \
      --remove 5:8 \
      --remove 15:18 \
      --json

Cada intervalo representa:

    inicio_em_segundos:fim_em_segundos

Adaptar a sintaxe ao padrão Typer
existente quando necessário.

### Planejar cortes derivados de análise

    video-editor plan-cuts \
      --project "AI_EDITOR_TEST_001" \
      --analysis "<analysis-json>" \
      --json

O arquivo de análise deverá utilizar
o contrato produzido pela TASK-003.

Validar identidade do projeto,
fingerprint, configuração e coordenadas.

Não aceitar intervalos arbitrários de
um arquivo de análise sem validação.

Não iniciar automaticamente uma nova
detecção de silêncios neste comando.

Essa composição será implementada
na TASK-005.

### Aplicar um plano

    video-editor apply-cuts \
      --project "AI_EDITOR_TEST_001" \
      --plan "<cut-plan-json>"

### Dry-run

    video-editor apply-cuts \
      --project "AI_EDITOR_TEST_001" \
      --plan "<cut-plan-json>" \
      --dry-run

O dry-run deverá validar a operação
e apresentar o resultado esperado,
sem modificar arquivos CapCut.

Permitir saída JSON.

Não exigir interação humana adicional
quando uma operação válida de aplicação
já tiver sido explicitamente solicitada.

Durante o desenvolvimento, executar
escritas exclusivamente em projetos
descartáveis autorizados.

### Observação

Os exemplos utilizam barras de continuação
apenas para facilitar a leitura.

Documentar comandos funcionais
em uma única linha para PowerShell.

## 23. Resultado estruturado

Exemplo conceitual:

    {
      "status": "success",
      "operation": "apply_cuts",
      "operation_id": "<id>",
      "project": "AI_EDITOR_TEST_001",
      "original_duration_us": 30000000,
      "final_duration_us": 22600000,
      "removed_duration_us": 7400000,
      "cuts_applied": 2,
      "segments_before": 1,
      "segments_after": 3,
      "backup_id": "<backup-id>",
      "structural_validation": "PASSED",
      "editor_validation": "NOT_PERFORMED",
      "warnings": []
    }

Os valores são ilustrativos.

Retornar sempre informações reais,
incluindo diferenças decorrentes
do alinhamento aos frames.

Não retornar o conteúdo integral
da timeline ou dos arquivos JSON
ao agente sem necessidade.

Manter a resposta compacta.

## 24. Tratamento de erros

Reutilizar a infraestrutura existente.

Códigos sugeridos:

- INVALID_CUT_INTERVAL
- INVALID_CUT_PLAN
- PROJECT_INCOMPATIBLE
- PROJECT_STATE_CHANGED
- MEDIA_STATE_CHANGED
- CAPCUT_PROJECT_OPEN
- CAPCUT_STATE_UNKNOWN
- REMOVAL_LIMIT_EXCEEDED
- EMPTY_TIMELINE_NOT_ALLOWED
- BACKUP_FAILED
- PROJECT_WRITE_FAILED
- PROJECT_VALIDATION_FAILED
- RECOVERY_REQUIRED

Estados operacionais:

- SUCCESS
- NO_CHANGES
- DRY_RUN
- BLOCKED
- FAILED
- ROLLED_BACK
- RECOVERY_REQUIRED

Quando ocorrer uma falha,
informar claramente:

- O problema.
- O código de erro.
- Se houve alteração no projeto.
- Se a recuperação foi realizada.
- Se existe backup disponível.
- Operation ID.

Registrar detalhes técnicos nos logs.

Não retornar stack traces extensos
ao agente durante operações normais.

## 25. Atualização das capacidades

Atualizar capabilities e doctor
para refletir a implementação real.

Exemplo:

    probe_media: AVAILABLE
    detect_silence: AVAILABLE
    analyze_project_silence: AVAILABLE
    plan_cuts: AVAILABLE
    remove_intervals: AVAILABLE
    write_project: AVAILABLE
    live_editing: NOT_VERIFIED

Os estados AVAILABLE para escrita
e remoção somente deverão ser
utilizados após a validação real
do adaptador no cenário suportado.

Não declarar suporte universal ao CapCut.

Diferenciar capacidade implementada
de compatibilidade do projeto selecionado.

## 26. Testes essenciais de desenvolvimento

Validar os comportamentos relevantes:

1. Remoção de intervalo interno.
2. Remoção no início.
3. Remoção no final.
4. Múltiplos intervalos.
5. Intervalos sobrepostos.
6. Aplicação correta de paddings.
7. Segmentos previamente cortados.
8. Corte atravessando segmentos.
9. Alinhamento temporal e de frames.
10. Nenhum corte válido.
11. Tentativa de remover toda a timeline.
12. Plano desatualizado.
13. CapCut aberto.
14. Falha durante a escrita.
15. Recuperação do estado anterior.
16. Preservação da mídia original.
17. Consistência dos arquivos espelhados.
18. Dry-run sem alteração.

Utilizar fixtures sintéticas quando
adequado para validar os cálculos.

Não testar escrita em projetos reais
do usuário.

Não estabelecer metas de cobertura.

Não executar testes durante operações
normais de edição.

## 27. Validação funcional no CapCut

Utilizar os projetos descartáveis
criados nas atividades anteriores.

Preservar os estados experimentais
já existentes.

Criar, se necessário, uma nova
cópia nativa descartável.

Nome sugerido:

    AI_EDITOR_TEST_TASK004

Realizar as seguintes validações.

### Cenário A — Corte explícito

Remover um intervalo conhecido.

Confirmar:

- Duração esperada.
- Segmentos esperados.
- Abertura no CapCut.
- Reprodução através do corte.
- Segmentos editáveis.

### Cenário B — Múltiplos cortes

Utilizar dois ou mais intervalos.

Confirmar:

- Ripple Delete correto.
- Continuidade da timeline.
- Duração final.
- Ausência de trechos incorretos.

### Cenário C — Projeto previamente cortado

Utilizar um projeto com múltiplos
segmentos da mesma mídia.

Confirmar que as coordenadas de
origem permanecem corretas.

### Cenário D — Cortes derivados de silêncio

Reutilizar a saída da TASK-003.

Gerar o plano considerando os paddings.

Aplicar o plano separadamente.

Confirmar que os silêncios selecionados
foram removidos e que as falas foram
preservadas conforme esperado.

### Cenário E — Recuperação

Simular uma falha controlada
em um projeto descartável.

Confirmar que a recuperação básica
restabelece um estado consistente.

Não repetir experimentos anteriores
quando a evidência existente for
suficiente para determinada validação.

Entretanto, validar o novo writer
de produção, pois ele não é o mesmo
script experimental da TASK-001.1.

## 28. Validação manual

Caso seja necessária participação
do usuário:

1. Informar qual projeto abrir.
2. Informar a duração esperada.
3. Informar os pontos de corte.
4. Solicitar reprodução.
5. Solicitar verificação do áudio.
6. Confirmar sincronização audiovisual.
7. Confirmar segmentos editáveis.
8. Salvar e fechar.
9. Reabrir o projeto.
10. Confirmar persistência.

Para validar sincronização, utilizar
quando possível uma mídia sintética
com marcadores visuais e sonoros
em posições temporais conhecidas.

Não declarar sincronização objetiva
como comprovada apenas porque o vídeo
abriu ou reproduziu normalmente.

Também validar um trecho de fala real
autorizado pelo usuário.

Registrar quais verificações foram
efetivamente realizadas.

## 29. Critérios de aceitação

- [ ] Motor genérico aceita intervalos.
- [ ] CutPlan é gerado corretamente.
- [ ] Paddings são aplicados corretamente.
- [ ] Coordenadas permanecem consistentes.
- [ ] Segmentos existentes são preservados
      quando não afetados pela edição.
- [ ] Segmentos são divididos corretamente.
- [ ] Ripple Delete funciona.
- [ ] Duração final está correta.
- [ ] Arquivos espelhados são atualizados.
- [ ] Projeto original selecionado continua
      editável no CapCut.
- [ ] Mídia original permanece intacta.
- [ ] Backup mínimo funciona.
- [ ] Recuperação básica foi validada.
- [ ] Dry-run não modifica projetos.
- [ ] Plano desatualizado é bloqueado.
- [ ] Escrita com CapCut aberto é bloqueada.
- [ ] Erros possuem resultados estruturados.
- [ ] Validações essenciais foram aprovadas.
- [ ] Projeto editado foi aberto, reproduzido,
      salvo e reaberto no CapCut.

Não exigir suporte a funcionalidades
avançadas fora do escopo.

Não exigir cobertura percentual.

Não declarar conclusão integral se
a escrita real ainda estiver pendente
de validação.

## 30. Documentação

Atualizar objetivamente:

- README.md
- docs/architecture.md
- docs/compatibility.md

Documentar:

- Comandos disponíveis.
- Formato do CutPlan.
- Coordenadas temporais.
- Limitações de escrita.
- Estratégia mínima de backup.
- Recuperação básica.
- Compatibilidade CapCut.
- Códigos de erro relevantes.

Não duplicar documentação existente.

## 31. Relatório final

Criar:

    docs/tasks/TASK-004-REPORT.md

Incluir:

1. Funcionalidades implementadas.
2. Arquivos criados e modificados.
3. Capacidades disponíveis.
4. Estratégia de transformação.
5. Arquivos CapCut modificados.
6. Estratégia de backup e recuperação.
7. Resultados dos cortes explícitos.
8. Resultados dos cortes derivados de silêncio.
9. Evidências da validação no CapCut.
10. Testes relevantes e resultados.
11. Limitações.
12. Bloqueios.
13. Status final.

Manter o relatório objetivo.

Diferenciar:

- Implementado.
- Testado.
- Validado no CapCut.
- Pendente de validação.
- Não suportado.

## 32. Resultado esperado

Ao finalizar esta atividade, o motor
deverá conseguir receber intervalos,
calcular a transformação e modificar
a timeline de um projeto existente.

O CapCut deverá abrir esse projeto
com os cortes efetivamente aplicados
e todos os segmentos restantes editáveis.

A próxima atividade, TASK-005,
combinará automaticamente:

    Project Reader
        +
    Audio Analysis
        +
    Silence Detection
        +
    Cut Planner
        +
    Timeline Editing Engine
        +
    CapCut Writer

Essa composição entregará a primeira
funcionalidade completa de remoção
automática de silêncios.

Não iniciar a TASK-005 automaticamente.

END OF TASK-004
