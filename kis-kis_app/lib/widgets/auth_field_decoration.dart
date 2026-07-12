import 'package:flutter/material.dart';

const _borderRadius = BorderRadius.all(Radius.circular(20));

const _borderWidth = 1.5;

OutlineInputBorder _authBorder(Color color) {
  return OutlineInputBorder(
    borderSide: BorderSide(color: color, width: _borderWidth),
    borderRadius: _borderRadius,
  );
}

InputDecoration authFieldDecoration({
  required String labelText,
  required IconData prefixIcon,
  required VoidCallback onClear,
}) {
  final enabledBorder = _authBorder(Colors.grey.withValues(alpha: 0.5));
  final focusBorder = _authBorder(Colors.blue.withValues(alpha: 0.8));
  final errorBorder = _authBorder(Colors.red.withValues(alpha: 0.8));
  final focusedErrorBorder = _authBorder(Colors.grey.withValues(alpha: 0.5));

  return InputDecoration(
    labelText: labelText,
    prefixIcon: Icon(prefixIcon, color: Colors.grey),
    suffixIcon: IconButton(
      onPressed: onClear,
      icon: const Icon(Icons.delete_outline, color: Colors.red),
    ),
    enabledBorder: enabledBorder,
    focusedBorder: focusBorder,
    errorBorder: errorBorder,
    focusedErrorBorder: focusedErrorBorder,
  );
}
