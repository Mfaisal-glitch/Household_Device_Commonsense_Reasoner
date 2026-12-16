# Demo script and viva preparation (KRR-A39)

## 5-minute live demo
1. `python -m krr_household.main rules` - show the 13 defaults, 7 exceptions, 3 meta-rules.
2. `python -m krr_household.main tables` - show the transition table (rows sum to 1).
3. `python -m krr_household.main demo` - walk through: night default -> device fault defeats D01/D13 ->
   retract fault (defaults come back) -> power outage (hard constraint) -> sensor fault (n-step from last reliable state).
4. `python -m krr_household.main test` - 14/14 pass.
5. `python -m krr_household.main interactive` - let the teacher type facts.

## Likely viva questions - short answers
- **What is non-monotonic here?** Adding power_outage removes the conclusion operational=True and defeats D01...; retracting it restores them.
- **Default vs exception?** A default holds unless declared abnormal; an exception is a strict rule that declares defaults abnormal (ab_D) and may assert literals.
- **How are conflicts resolved?** Specificity (M1): higher specificity wins, union on ties; strict beats default (M2).
- **How is incomplete knowledge handled?** Unknown facts never fire rules; unknown fault flags are assumed absent; with no current state the stationary distribution is used.
- **Why Markov?** States + transitions + probabilities capture how device load evolves; period-conditioned tables capture time-of-day.
- **How are states defined?** Training percentiles P25/P75/P95 of Appliances (50/100/340 Wh per 10 min).
- **Why does the hybrid not beat the Markov chain in normal operation?** The defaults are hand-written preferences; D05, D08, D11 are not supported by data. Their value is explanation and robustness to exceptions (sensor faults, outage).
- **What is regime change?** If a hard exception leaves <5 % Markov mass inside the expectation, the chain's evidence is dropped and the stationary law restricted to the expectation is used (found via test TC12).
- **Limitations?** Aggregate load of one house, unlabelled exceptions (simulated), first-order chain, hand-set eps, idealised fault detector.
