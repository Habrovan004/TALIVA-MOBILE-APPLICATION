import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../app/localization/app_localizations.dart';
import '../../../app/theme/app_theme.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/language_picker.dart';
import '../../../core/widgets/place_image.dart';

class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  static const _kilimanjaroImage =
      'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f7/View_of_Mt._Kilimanjaro.jpg/1280px-View_of_Mt._Kilimanjaro.jpg';

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Scaffold(
      body: Stack(
        fit: StackFit.expand,
        children: [
          const PlaceImage(
            color: Color(0xFF59796B),
            imageUrl: _kilimanjaroImage,
          ),
          const DecoratedBox(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: [
                  Color(0x55101713),
                  Color(0x10202720),
                  Color(0xF20F211A),
                ],
                stops: [0, 0.32, 1],
              ),
            ),
          ),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(24, 16, 24, 26),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      BrandMark(light: true),
                      LanguagePicker(light: true),
                    ],
                  ),
                  const Spacer(),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 8,
                    ),
                    decoration: BoxDecoration(
                      color: TalivaColors.orange,
                      borderRadius: BorderRadius.circular(30),
                    ),
                    child: const Text(
                      'NORTHERN TANZANIA',
                      style: TextStyle(
                        color: TalivaColors.charcoal,
                        fontSize: 10,
                        fontWeight: FontWeight.w900,
                        letterSpacing: 1.7,
                      ),
                    ),
                  ),
                  const SizedBox(height: 18),
                  Text(
                    l10n.text('welcomeTitle'),
                    style: Theme.of(context).textTheme.headlineLarge?.copyWith(
                          color: Colors.white,
                          fontSize: 48,
                          height: 1.01,
                        ),
                  ),
                  const SizedBox(height: 14),
                  ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 330),
                    child: Text(
                      l10n.text('welcomeBody'),
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 16,
                        height: 1.45,
                      ),
                    ),
                  ),
                  const SizedBox(height: 30),
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton(
                      onPressed: () => context.go('/register'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: TalivaColors.orange,
                        foregroundColor: TalivaColors.charcoal,
                      ),
                      child: Text(l10n.text('createAccount')),
                    ),
                  ),
                  const SizedBox(height: 10),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton(
                      onPressed: () => context.go('/login'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: Colors.white,
                        side: const BorderSide(color: Colors.white70),
                        minimumSize: const Size.fromHeight(54),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(18),
                        ),
                      ),
                      child: Text(l10n.text('signIn')),
                    ),
                  ),
                  Align(
                    child: TextButton.icon(
                      onPressed: () => context.go('/onboarding'),
                      icon: const Icon(Icons.play_circle_outline_rounded,
                          color: Colors.white70),
                      label: Text(
                        l10n.text('takeTour'),
                        style: const TextStyle(color: Colors.white70),
                      ),
                    ),
                  ),
                  Align(
                    child: TextButton(
                      onPressed: () => context.go('/home'),
                      child: Text(
                        l10n.text('continueAsGuest'),
                        style: const TextStyle(
                          color: Colors.white70,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 4),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
