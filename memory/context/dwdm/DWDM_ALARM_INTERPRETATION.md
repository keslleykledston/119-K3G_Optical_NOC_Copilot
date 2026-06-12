# DWDM Alarm Interpretation

## LOS
- **Friendly:** Perda de sinal óptico
- **Placa provável:** OPS
- **Impacto:** Perda do trecho protegido e risco para sites a jusante
- **Runbook:** LOSS_OF_SIGNAL

## LOSS_OF_SIGNAL
- **Friendly:** Perda de sinal óptico
- **Placa provável:** OPS
- **Impacto:** Perda do trecho protegido
- **Runbook:** LOSS_OF_SIGNAL

## GAIN
- **Friendly:** Degradação de ganho óptico
- **Placa provável:** Amplifier
- **Impacto:** Degradação de potência no span amplificado
- **Runbook:** OPTICAL_DEGRADATION

## ALS
- **Friendly:** Laser desabilitado (ALS)
- **Placa provável:** Amplifier
- **Impacto:** Amplificador desligado — perda de continuidade no trecho
- **Runbook:** OPTICAL_DEGRADATION

## POUT
- **Friendly:** Potência de saída anormal
- **Placa provável:** Amplifier
- **Impacto:** Degradação óptica no trecho amplificado
- **Runbook:** OPTICAL_DEGRADATION

## FEC
- **Friendly:** Erros FEC elevados
- **Placa provável:** Transponder
- **Impacto:** Degradação de qualidade do canal de cliente
- **Runbook:** OPTICAL_DEGRADATION

## UNKNOWN
- **Friendly:** Alarme não classificado
- **Placa provável:** —
- **Impacto:** Impacto operacional a confirmar
- **Runbook:** FLAPPING
