import 'package:flutter/material.dart';

abstract final class TalivaColors {
  static const forest = Color(0xFF174C3C);
  static const cream = Color(0xFFF7F4EC);
  static const sand = Color(0xFFDCC9A3);
  static const orange = Color(0xFFE58A3A);
  static const charcoal = Color(0xFF252B27);
  static const muted = Color(0xFF747A72);
  static const paleGreen = Color(0xFFE8EEE7);
  static const border = Color(0xFFE4E1D8);
}

abstract final class AppTheme {
  static ThemeData get light {
    const scheme = ColorScheme.light(
      primary: TalivaColors.forest,
      onPrimary: Colors.white,
      secondary: TalivaColors.orange,
      onSecondary: TalivaColors.charcoal,
      surface: Colors.white,
      onSurface: TalivaColors.charcoal,
      error: Color(0xFFB42318),
      onError: Colors.white,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: TalivaColors.cream,
      fontFamily: 'Roboto',
      textTheme: const TextTheme(
        headlineLarge: TextStyle(
          fontSize: 38,
          height: 1.06,
          fontWeight: FontWeight.w800,
          letterSpacing: -1.1,
          color: TalivaColors.charcoal,
        ),
        headlineMedium: TextStyle(
          fontSize: 29,
          height: 1.12,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.6,
          color: TalivaColors.charcoal,
        ),
        titleLarge: TextStyle(
          fontSize: 21,
          fontWeight: FontWeight.w700,
          color: TalivaColors.charcoal,
        ),
        titleMedium: TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w700,
          color: TalivaColors.charcoal,
        ),
        bodyLarge: TextStyle(
          fontSize: 16,
          height: 1.45,
          color: TalivaColors.charcoal,
        ),
        bodyMedium: TextStyle(
          fontSize: 14,
          height: 1.45,
          color: TalivaColors.muted,
        ),
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: TalivaColors.cream,
        foregroundColor: TalivaColors.charcoal,
        elevation: 0,
        centerTitle: false,
        surfaceTintColor: Colors.transparent,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 18,
          vertical: 17,
        ),
        hintStyle: const TextStyle(color: TalivaColors.muted),
        labelStyle: const TextStyle(color: TalivaColors.muted),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: TalivaColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: TalivaColors.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: TalivaColors.forest, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: Color(0xFFB42318)),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: TalivaColors.forest,
          foregroundColor: Colors.white,
          minimumSize: const Size.fromHeight(56),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
          ),
          textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
          elevation: 0,
        ),
      ),
      bottomNavigationBarTheme: const BottomNavigationBarThemeData(
        backgroundColor: Colors.white,
        selectedItemColor: TalivaColors.forest,
        unselectedItemColor: TalivaColors.muted,
        type: BottomNavigationBarType.fixed,
        elevation: 10,
      ),
    );
  }
}
