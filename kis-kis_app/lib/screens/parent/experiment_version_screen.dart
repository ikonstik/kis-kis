import 'package:flutter/material.dart';

import '../../providers/experiment_version.dart';

class ExperimentVersionScreen extends StatelessWidget {
  const ExperimentVersionScreen({super.key, required this.currentVersion});

  final ExperimentVersion currentVersion;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Выбор версии для показа')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          for (final version in [
            ExperimentVersion.a,
            ExperimentVersion.b,
            ExperimentVersion.c,
            ExperimentVersion.normal,
          ])
            Card(
              child: ListTile(
                title: Text(version.label),
                trailing: Icon(
                  currentVersion == version
                      ? Icons.radio_button_checked
                      : Icons.radio_button_unchecked,
                ),
                onTap: () => Navigator.pop(context, version),
              ),
            ),
        ],
      ),
    );
  }
}
