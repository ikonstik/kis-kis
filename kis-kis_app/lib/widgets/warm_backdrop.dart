import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/app_colors.dart';

class WarmBackdrop extends StatefulWidget {
  const WarmBackdrop({super.key, required this.child});

  final Widget child;

  @override
  State<WarmBackdrop> createState() => _WarmBackdropState();
}

class _WarmBackdropState extends State<WarmBackdrop>
    with SingleTickerProviderStateMixin {
  late final AnimationController _pulse;

  @override
  void initState() {
    super.initState();
    _pulse = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 14),
    )..repeat();
  }

  @override
  void dispose() {
    _pulse.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: AppColors.cream,
      child: Stack(
        fit: StackFit.expand,
        children: [
          const DecoratedBox(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  AppColors.cream,
                  AppColors.peachMist,
                  Color(0xFFF8EBDA),
                ],
              ),
            ),
          ),
          AnimatedBuilder(
            animation: _pulse,
            builder: (context, _) {
              final t = _pulse.value;
              return Stack(
                children: [
                  _orb(
                    alignment: Alignment(
                      -0.95 + 0.08 * math.sin(t * math.pi * 2),
                      -0.85,
                    ),
                    size: 240,
                    color: AppColors.blush.withValues(alpha: 0.45),
                  ),
                  _orb(
                    alignment: Alignment(
                      0.95,
                      -0.15 + 0.1 * math.cos(t * math.pi * 2),
                    ),
                    size: 200,
                    color: AppColors.honey.withValues(alpha: 0.22),
                  ),
                  _orb(
                    alignment: Alignment(-0.7, 0.95),
                    size: 260,
                    color: AppColors.clay.withValues(alpha: 0.1),
                  ),
                ],
              );
            },
          ),
          widget.child,
        ],
      ),
    );
  }

  Widget _orb({
    required Alignment alignment,
    required double size,
    required Color color,
  }) {
    return Align(
      alignment: alignment,
      child: IgnorePointer(
        child: Container(
          width: size,
          height: size,
          decoration: BoxDecoration(shape: BoxShape.circle, color: color),
        ),
      ),
    );
  }
}
