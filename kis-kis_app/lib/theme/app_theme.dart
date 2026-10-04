import 'package:flutter/material.dart';

import 'app_colors.dart';

class AppTheme {
  static ThemeData get light {
    const colorScheme = ColorScheme(
      brightness: Brightness.light,
      primary: AppColors.clay,
      onPrimary: Colors.white,
      primaryContainer: AppColors.blush,
      onPrimaryContainer: AppColors.cocoa,
      secondary: AppColors.honey,
      onSecondary: AppColors.cocoa,
      secondaryContainer: Color(0xFFF6E2B3),
      onSecondaryContainer: AppColors.cocoa,
      tertiary: AppColors.clayDeep,
      onTertiary: Colors.white,
      error: Color(0xFFB42318),
      onError: Colors.white,
      surface: AppColors.ivory,
      onSurface: AppColors.cocoa,
      onSurfaceVariant: AppColors.cocoaMuted,
      outline: AppColors.outline,
      outlineVariant: Color(0xFFECDCC8),
      surfaceContainerLowest: AppColors.ivory,
      surfaceContainerLow: AppColors.sand,
      surfaceContainerHighest: AppColors.peachMist,
      inverseSurface: AppColors.cocoa,
      onInverseSurface: AppColors.cream,
      inversePrimary: AppColors.blush,
      shadow: Color(0x333A2A1C),
      scrim: Color(0x663A2A1C),
    );

    final baseText = ThemeData(brightness: Brightness.light).textTheme.apply(
      bodyColor: AppColors.cocoa,
      displayColor: AppColors.cocoa,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: Colors.transparent,
      splashColor: AppColors.clay.withValues(alpha: 0.12),
      highlightColor: AppColors.honey.withValues(alpha: 0.08),
      textTheme: baseText.copyWith(
        headlineLarge: baseText.headlineLarge?.copyWith(
          fontWeight: FontWeight.w800,
          letterSpacing: -0.6,
        ),
        headlineSmall: baseText.headlineSmall?.copyWith(
          fontWeight: FontWeight.w700,
        ),
        titleLarge: baseText.titleLarge?.copyWith(fontWeight: FontWeight.w700),
        titleMedium: baseText.titleMedium?.copyWith(
          fontWeight: FontWeight.w600,
        ),
      ),
      appBarTheme: const AppBarTheme(
        centerTitle: true,
        elevation: 0,
        scrolledUnderElevation: 0,
        backgroundColor: Colors.transparent,
        foregroundColor: AppColors.cocoa,
        surfaceTintColor: Colors.transparent,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AppColors.ivory,
        hintStyle: const TextStyle(color: AppColors.cocoaMuted),
        labelStyle: const TextStyle(color: AppColors.cocoaMuted),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: AppColors.outline),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: AppColors.outline),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: AppColors.clay, width: 1.6),
        ),
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 14,
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.clay,
          foregroundColor: Colors.white,
          elevation: 0,
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 15),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
          ),
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 16),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: AppColors.clay,
          foregroundColor: Colors.white,
          elevation: 0,
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.cocoa,
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          side: const BorderSide(color: AppColors.outline, width: 1.4),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
          ),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(foregroundColor: AppColors.clayDeep),
      ),
      cardTheme: CardThemeData(
        color: AppColors.ivory.withValues(alpha: 0.92),
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(22),
          side: const BorderSide(color: AppColors.outline),
        ),
      ),
      chipTheme: ChipThemeData(
        selectedColor: AppColors.blush,
        backgroundColor: AppColors.ivory,
        disabledColor: AppColors.sand,
        side: const BorderSide(color: AppColors.outline),
        labelStyle: const TextStyle(color: AppColors.cocoa),
        secondaryLabelStyle: const TextStyle(color: AppColors.cocoa),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: AppColors.ivory,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      ),
      bottomSheetTheme: const BottomSheetThemeData(
        backgroundColor: AppColors.ivory,
        surfaceTintColor: Colors.transparent,
        showDragHandle: true,
        dragHandleColor: AppColors.outline,
      ),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: AppColors.cocoa,
        contentTextStyle: const TextStyle(color: AppColors.cream),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
      floatingActionButtonTheme: const FloatingActionButtonThemeData(
        backgroundColor: AppColors.clay,
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      dividerTheme: const DividerThemeData(color: AppColors.outline),
      progressIndicatorTheme: const ProgressIndicatorThemeData(
        color: AppColors.clay,
      ),
      segmentedButtonTheme: SegmentedButtonThemeData(
        style: ButtonStyle(
          backgroundColor: WidgetStateProperty.resolveWith((states) {
            if (states.contains(WidgetState.selected)) {
              return AppColors.blush;
            }
            return AppColors.ivory;
          }),
          foregroundColor: WidgetStateProperty.all(AppColors.cocoa),
          side: WidgetStateProperty.all(
            const BorderSide(color: AppColors.outline),
          ),
        ),
      ),
    );
  }
}
