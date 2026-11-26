import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../app/localization/app_localizations.dart';
import '../../../app/theme/app_theme.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/place_image.dart';

class OnboardingScreen extends StatefulWidget {
  const OnboardingScreen({super.key});

  @override
  State<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends State<OnboardingScreen> {
  final _controller = PageController();
  int _page = 0;

  static const _images = [
    'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f7/View_of_Mt._Kilimanjaro.jpg/1280px-View_of_Mt._Kilimanjaro.jpg',
    'https://upload.wikimedia.org/wikipedia/commons/thumb/c/cf/Serengeti_landscape_%281%29_%2828598735246%29.jpg/960px-Serengeti_landscape_%281%29_%2828598735246%29.jpg',
    null,
  ];

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final titles = ['onboard1Title', 'onboard2Title', 'onboard3Title'];
    final bodies = ['onboard1Body', 'onboard2Body', 'onboard3Body'];
    final isLast = _page == titles.length - 1;
    return Scaffold(
      backgroundColor: TalivaColors.cream,
      body: SafeArea(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const BrandMark(compact: true),
                  TextButton(
                    onPressed: () => context.go('/home'),
                    child: Text(l10n.text('skip')),
                  ),
                ],
              ),
            ),
            Expanded(
              child: PageView.builder(
                controller: _controller,
                itemCount: titles.length,
                onPageChanged: (index) => setState(() => _page = index),
                itemBuilder: (context, index) => Padding(
                  padding: const EdgeInsets.fromLTRB(20, 4, 20, 8),
                  child: LayoutBuilder(
                    builder: (context, constraints) {
                      final compact = constraints.maxHeight < 680;
                      return Column(
                        children: [
                          Expanded(
                            flex: compact ? 4 : 6,
                            child: ClipRRect(
                              borderRadius: BorderRadius.circular(30),
                              child: Stack(
                                fit: StackFit.expand,
                                children: [
                                  PlaceImage(
                                    color: const Color(0xFF6E8263),
                                    imageUrl: _images[index],
                                    icon: index == 2
                                        ? Icons.explore_rounded
                                        : Icons.landscape_rounded,
                                  ),
                                  DecoratedBox(
                                    decoration: BoxDecoration(
                                      gradient: LinearGradient(
                                        begin: Alignment.topCenter,
                                        end: Alignment.bottomCenter,
                                        colors: [
                                          Colors.transparent,
                                          Colors.black.withValues(alpha: 0.28),
                                        ],
                                      ),
                                    ),
                                  ),
                                  Positioned(
                                    left: 22,
                                    bottom: 20,
                                    child: Text(
                                      '0${index + 1} / 03',
                                      style: const TextStyle(
                                        color: Colors.white,
                                        fontWeight: FontWeight.w800,
                                        letterSpacing: 2,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          Expanded(
                            flex: compact ? 6 : 5,
                            child: Padding(
                              padding: EdgeInsets.fromLTRB(
                                10,
                                compact ? 14 : 22,
                                10,
                                8,
                              ),
                              child: SingleChildScrollView(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      l10n.text(titles[index]),
                                      style: Theme.of(
                                        context,
                                      ).textTheme.headlineMedium,
                                    ),
                                    const SizedBox(height: 12),
                                    Text(
                                      l10n.text(bodies[index]),
                                      style: Theme.of(
                                        context,
                                      ).textTheme.bodyLarge,
                                    ),
                                    SizedBox(height: compact ? 20 : 24),
                                    Row(
                                      children: List.generate(
                                        titles.length,
                                        (dot) => AnimatedContainer(
                                          duration: const Duration(
                                            milliseconds: 220,
                                          ),
                                          width: dot == _page ? 26 : 7,
                                          height: 7,
                                          margin: const EdgeInsets.only(
                                            right: 6,
                                          ),
                                          decoration: BoxDecoration(
                                            color: dot == _page
                                                ? TalivaColors.forest
                                                : TalivaColors.sand,
                                            borderRadius: BorderRadius.circular(
                                              8,
                                            ),
                                          ),
                                        ),
                                      ),
                                    ),
                                    const SizedBox(height: 16),
                                    SizedBox(
                                      width: double.infinity,
                                      child: ElevatedButton.icon(
                                        onPressed: () {
                                          if (isLast) {
                                            context.go('/register');
                                          } else {
                                            _controller.nextPage(
                                              duration: const Duration(
                                                milliseconds: 360,
                                              ),
                                              curve: Curves.easeOutCubic,
                                            );
                                          }
                                        },
                                        icon: Icon(
                                          isLast
                                              ? Icons.arrow_forward_rounded
                                              : Icons.east_rounded,
                                        ),
                                        label: Text(
                                          l10n.text(
                                            isLast ? 'getStarted' : 'next',
                                          ),
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                        ],
                      );
                    },
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
