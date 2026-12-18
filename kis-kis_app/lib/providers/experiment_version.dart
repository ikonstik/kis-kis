import 'package:flutter_riverpod/flutter_riverpod.dart';

const experimentVersionsEnabled = bool.fromEnvironment('ENABLE_ABC_DEMO');

enum ExperimentVersion {
  normal('Обычный режим'),
  a('Версия A'),
  b('Версия B'),
  c('Версия C');

  const ExperimentVersion(this.label);

  final String label;

  bool get isExperiment => this != ExperimentVersion.normal;
  bool get showsHistory => this != ExperimentVersion.a;
  bool get showsPreferences => this == ExperimentVersion.normal || this == ExperimentVersion.c;
}

// The choice is local to the current app session; it does not change server data.
final experimentVersionProvider = StateProvider<ExperimentVersion>(
  (ref) => ExperimentVersion.normal,
);
