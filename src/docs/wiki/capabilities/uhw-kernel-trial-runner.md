---
capability: uhw-kernel-trial-runner
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe@18a7d544e9
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.PendingProbe.__init__@3c2a591ec6
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner@91cf72cd55
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.__init__@cdb0ff85fc
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_model@2af9d9595f
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.take_probe@9bbd7820b6
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.run@216ac79914
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.play@2ea2d51342
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.wait_for_result@28b4a7b10a
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence@abfcd87316
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_unfinished@47e8ae6ad6
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.close_finished@4193f6ad6b
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.probe@35c15b9825
  - unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.discard@fc6930eb21
---
# Running one vetting trial and its probe

`uhw_kernel.trial_runner` runs one trial and one probe for the persona host. It reaches the host's registry, sessions and launch path. The verdict rules are on [[uhw-kernel-vetting]] and the evidence readers on [[uhw-kernel-vetting-trial]].

- `TrialRunner` is built by the host and holds the probes that wait for their verdict. `PendingProbe` is what a probe needs from the trial before it: the open row, the run directory and the manifest.
- `read_model` gives the model a trial asks for, else the chief of staff manifest's model. It raises `invalid_value` when that file is missing.
- `run` runs one trial of an engine's version and returns a `TrialOutcome`. A run with no verdict closes its row as a failed spawn; one with a verdict leaves the row open for the probe. A run directory that cannot be made (a failed `git init`) gives the unfinished outcome `configuration`, with the cause as detail. That run has no row to close.
- `play` launches the trial's session, sends its one message and reads the turn. A launch that failed gives the cause of the reason word its row records, and the sentence of the session's refusal as the detail. `wait_for_result` waits for the result or for the run to be unable to finish.
- `read_evidence` makes the three checks of the verdict from what the run left and writes the run directory's record.
- `close_unfinished` closes the row of a run with no verdict; with a detail, the row's `closed_reason` reads `spawn failed: <reason> (<detail>)`. `close_finished` closes the row of a run with a verdict, once its probe is over.
- `take_probe` takes the probe the last trial of an engine left. `probe` launches the row once more and puts one `control_request` line to it, with no model call. `discard` closes the row of a probe that will not run.
