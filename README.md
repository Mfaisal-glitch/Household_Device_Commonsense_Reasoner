# KRR-A39 - Household Device Commonsense Reasoner
**Student:** Muhammad Faisal | **Reg. No.:** 17016 | **Course:** Knowledge Representation and Reasoning (BS AI, 5th sem.)

Default reasoning, exceptions and belief revision over a Markov model of household appliance behaviour,
using the UCI *Appliances Energy Prediction* dataset (id 374).

## Folder layout
```
data/energydata_complete.csv      real UCI dataset (19,735 rows, 10-minute readings)
krr_household/
    data_prep.py                  load, clean, features, split, thresholds, state discretisation
    markov_model.py               Markov chain (global + 4 period-conditioned), n-step, stationary, sojourn
    knowledge_base.py             13 defaults + 7 exceptions + 3 meta-rules, inference engine, belief revision session
    reasoner.py                   hybrid Markov + knowledge-base prediction (soft / hard constraints, regime change)
    pipeline.py                   build_system()
    test_cases.py                 14 test cases (12 required + 2 extra)
    evaluate.py                   all experiments, figures, tables, logs
    main.py                       CLI: demo | interactive | test | tables | rules
app.py                            Streamlit web demo (streamlit run app.py)
make_screenshots.py               console "screenshots" + logs
build_report.py                   regenerates the Word report from outputs/results.json
outputs/
    KRR-A39_Project_Report_17016.docx / .pdf    the report (29 pages)
    results.json, transition_table_*.csv, prepared_dataset_sample.csv
    figures/                      all figures and console screenshots
    logs/                         demo_log.txt, test_log.txt, evaluation_log.txt, full_run_log.txt
```

## Run
```
pip install -r requirements.txt
streamlit run app.py                       # web app: reasoner, belief-revision demo, tables, KB, tests
python -m krr_household.main demo          # scripted belief-revision demo (use this in class)
python -m krr_household.main interactive   # tell / untell / ask / trace
python -m krr_household.main test          # 14 test cases
python -m krr_household.main rules         # list the 23 knowledge elements
python -m krr_household.main tables        # transition tables
python -m krr_household.evaluate           # all experiments (about 10 s)
python make_screenshots.py                 # console screenshots
python build_report.py                     # rebuild the report (edit CONFIG at the top first)
```
Interactive example:
```
krr> tell period=NIGHT current_state=STANDBY
krr> ask
krr> tell power_outage=true
krr> trace
krr> untell power_outage
```
Facts: period (NIGHT/MORNING/DAY/EVENING), weekend, lights_on, current_state, kitchen_humidity_rising,
power_outage, sensor_fault, device_fault, away_mode, guests, power_saving, appliance_cycle.

## Before you submit
Open `build_report.py`, set `university` and `instructor` in `CONFIG`, then run `python build_report.py`
(or edit the title page directly in the .docx).
