import 'package:flutter/material.dart';

import '../legal/consent_texts.dart';
import '../theme/app_colors.dart';

Future<void> showConsentDialog(BuildContext context, ConsentDoc consent) {
  return showDialog<void>(
    context: context,
    builder: (context) => AlertDialog(
      title: Text(consent.title),
      content: SingleChildScrollView(
        child: Text(consent.body, style: const TextStyle(height: 1.45)),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Закрыть'),
        ),
      ],
    ),
  );
}

class ConsentCheckbox extends StatelessWidget {
  const ConsentCheckbox({
    super.key,
    required this.consent,
    required this.value,
    required this.onChanged,
    this.errorText,
  });

  final ConsentDoc consent;
  final bool value;
  final ValueChanged<bool> onChanged;
  final String? errorText;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            Checkbox(
              value: value,
              onChanged: (next) => onChanged(next ?? false),
            ),
            Expanded(
              child: InkWell(
                onTap: () => showConsentDialog(context, consent),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 8),
                  child: Text(
                    consent.title,
                    style: const TextStyle(
                      fontWeight: FontWeight.w700,
                      color: AppColors.clayDeep,
                      decoration: TextDecoration.underline,
                      decorationColor: AppColors.clayDeep,
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
        if (errorText != null)
          Padding(
            padding: const EdgeInsets.only(left: 12, bottom: 4),
            child: Text(
              errorText!,
              style: const TextStyle(color: Colors.red, fontSize: 12),
            ),
          ),
      ],
    );
  }
}

class ConsentLink extends StatelessWidget {
  const ConsentLink({super.key, required this.consent});

  final ConsentDoc consent;

  @override
  Widget build(BuildContext context) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(
        consent.title,
        style: const TextStyle(
          fontWeight: FontWeight.w600,
          color: AppColors.clayDeep,
          decoration: TextDecoration.underline,
          decorationColor: AppColors.clayDeep,
        ),
      ),
      trailing: const Icon(Icons.chevron_right_rounded, color: AppColors.cocoaMuted),
      onTap: () => showConsentDialog(context, consent),
    );
  }
}
