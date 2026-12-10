# Simulador independente da unidade M1

## Objetivo
Simular a acidificação da corrente líquida em M1 e estimar o limite termodinâmico
de recuperação de CO₂ por equilíbrio líquido–gás. A corrente 5 é informada
manualmente pelo usuário; a unidade C1 não é simulada.

## Arquivos
- `app_m1.py`: interface Streamlit.
- `modelo_m1.py`: balanços de M1 e modelos de equilíbrio de recuperação.
- `quimica_carbonato.py`: especiação, equilíbrio ácido–base, atividade e Henry.
- `requirements.txt`: dependências.

## Execução local
```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app_m1.py
```

## Entradas
- Corrente 5: pH, CT e vazão volumétrica; [Na+] pode ser informado.
- Acidificação: temperatura, meta de fração α₀ e concentração de HCl.
- Recuperação: composição e pressão do gás; reservatório infinito ou vazão de gás finita.

## Interpretação
A recuperação calculada é um limite de equilíbrio, não a eficiência real de um
equipamento. O modelo não inclui cinética, transferência de massa, área interfacial,
agitação ou tempo de residência. As hipóteses e limitações estão descritas na
interface e nos módulos de cálculo.
