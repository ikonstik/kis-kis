import 'package:flutter/material.dart';

import '../theme/app_colors.dart';

const _borderRadius = BorderRadius.all(Radius.circular(20));
const _borderWidth = 1.4;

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
  return InputDecoration(
    labelText: labelText,
    prefixIcon: Icon(prefixIcon, color: AppColors.cocoaMuted),
    suffixIcon: IconButton(
      onPressed: onClear,
      icon: const Icon(Icons.close_rounded, color: AppColors.cocoaMuted),
    ),
    enabledBorder: _authBorder(AppColors.outline),
    focusedBorder: _authBorder(AppColors.clay),
    errorBorder: _authBorder(const Color(0xFFB42318)),
    focusedErrorBorder: _authBorder(const Color(0xFFB42318)),
  );
}
