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
  VoidCallback? onClear,
  Widget? suffixIcon,
}) {
  return InputDecoration(
    labelText: labelText,
    prefixIcon: Icon(prefixIcon, color: AppColors.cocoaMuted),
    suffixIcon:
        suffixIcon ??
        (onClear == null
            ? null
            : IconButton(
                onPressed: onClear,
                icon: const Icon(
                  Icons.close_rounded,
                  color: AppColors.cocoaMuted,
                ),
              )),
    enabledBorder: _authBorder(AppColors.outline),
    focusedBorder: _authBorder(AppColors.clay),
    errorBorder: _authBorder(const Color(0xFFB42318)),
    focusedErrorBorder: _authBorder(const Color(0xFFB42318)),
  );
}

class HoldToRevealSuffix extends StatelessWidget {
  const HoldToRevealSuffix({
    super.key,
    required this.visible,
    required this.onHoldChanged,
  });

  final bool visible;
  final ValueChanged<bool> onHoldChanged;

  @override
  Widget build(BuildContext context) {
    return Listener(
      onPointerDown: (_) => onHoldChanged(true),
      onPointerUp: (_) => onHoldChanged(false),
      onPointerCancel: (_) => onHoldChanged(false),
      child: IconButton(
        onPressed: () {},
        tooltip: 'Удерживайте, чтобы показать пароль',
        icon: Icon(
          visible ? Icons.visibility_rounded : Icons.visibility_off_rounded,
          color: AppColors.cocoaMuted,
        ),
      ),
    );
  }
}
