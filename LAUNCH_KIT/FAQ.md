# Frequently asked questions

**Is it clinical software?** No clinical intended use or validation is claimed; see intended_use.md.

**Does data leave my computer?** Ordinary analysis is local. Explicit dataset acquisition and dependency installation use the network. Sharing exports is your decision; reports can contain identifiers.

**Is the source free?** The supplied code retains MIT licensing. Paid onboarding/support may be offered separately after business setup; no purchase or activation is needed to run it.

**Does significance prove neural memory?** No. Nonstationarity, dwell structure, modeling and preprocessing choices can explain rejection. The report makes these assumptions explicit.

**Can it replace MNE, EEGLAB or Brainstorm?** It builds on MNE and offers a focused workflow. Established suites have broader ecosystems and complementary strengths.

**Which platforms were actually tested?** Native Apple Silicon macOS. Other targets have installation guidance and a CI matrix, but need native execution before support promises.

**Can I use short trials?** Descriptive event APIs support independent segments; a complete experiment also needs sufficient train/test data for continuous lag prediction and otherwise fails clearly.
