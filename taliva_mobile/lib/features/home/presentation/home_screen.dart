import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/localization/app_localizations.dart';
import '../../../app/theme/app_theme.dart';
import '../../../core/widgets/language_picker.dart';
import '../../../core/widgets/place_image.dart';
import '../../../core/widgets/section_heading.dart';
import '../../authentication/application/auth_controller.dart';
import '../data/sample_destinations.dart';

final savedDestinationProvider = StateProvider<Set<String>>(
  (ref) => <String>{},
);

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  int _tab = 0;
  String _query = '';

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final saved = ref.watch(savedDestinationProvider);
    final title = switch (_tab) {
      1 => l.text('exploreTitle'),
      2 => l.text('savedTitle'),
      3 => l.text('profileTitle'),
      _ => '',
    };
    return Scaffold(
      appBar: _tab == 0
          ? null
          : AppBar(
              title: Text(title),
              actions: const [LanguagePicker(), SizedBox(width: 12)],
            ),
      body: IndexedStack(
        index: _tab,
        children: [
          _homeBody(context, l, saved),
          _destinationList(context, l, sampleDestinations.toList()),
          _destinationList(
            context,
            l,
            sampleDestinations
                .where((item) => saved.contains(item.name))
                .toList(),
          ),
          _profileBody(context, l),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (index) => setState(() => _tab = index),
        destinations: [
          NavigationDestination(
            icon: const Icon(Icons.home_outlined),
            selectedIcon: const Icon(Icons.home_rounded),
            label: l.text('home'),
          ),
          NavigationDestination(
            icon: const Icon(Icons.explore_outlined),
            selectedIcon: const Icon(Icons.explore_rounded),
            label: l.text('explore'),
          ),
          NavigationDestination(
            icon: const Icon(Icons.bookmark_border_rounded),
            selectedIcon: const Icon(Icons.bookmark_rounded),
            label: l.text('saved'),
          ),
          NavigationDestination(
            icon: const Icon(Icons.person_outline_rounded),
            selectedIcon: const Icon(Icons.person_rounded),
            label: l.text('profile'),
          ),
        ],
      ),
    );
  }

  Widget _homeBody(
    BuildContext context,
    AppLocalizations l,
    Set<String> saved,
  ) {
    final filtered = sampleDestinations
        .where(
          (d) => '${d.name} ${d.region}'.toLowerCase().contains(
                _query.toLowerCase(),
              ),
        )
        .toList();
    return CustomScrollView(
      slivers: [
        SliverToBoxAdapter(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(22, 16, 22, 18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            l.text('homeGreeting'),
                            style: const TextStyle(
                              color: TalivaColors.muted,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            l.text('homeHeadline'),
                            style: Theme.of(context).textTheme.headlineMedium,
                          ),
                        ],
                      ),
                    ),
                    const LanguagePicker(),
                  ],
                ),
                const SizedBox(height: 20),
                TextField(
                  onChanged: (value) => setState(() => _query = value.trim()),
                  decoration: InputDecoration(
                    hintText: l.text('searchHint'),
                    prefixIcon: const Icon(Icons.search_rounded),
                    suffixIcon: const Icon(Icons.tune_rounded),
                  ),
                ),
                const SizedBox(height: 25),
                SectionHeading(
                  title: l.text('featured'),
                  action: l.text('seeAll'),
                ),
                const SizedBox(height: 14),
                SizedBox(
                  height: 232,
                  child: ListView.separated(
                    scrollDirection: Axis.horizontal,
                    itemCount: filtered.length,
                    separatorBuilder: (context, index) =>
                        const SizedBox(width: 14),
                    itemBuilder: (context, index) => _destinationCard(
                      context,
                      filtered[index],
                      saved,
                      width: 264,
                    ),
                  ),
                ),
                const SizedBox(height: 25),
                Row(
                  children: [
                    const Icon(
                      Icons.auto_awesome_rounded,
                      color: TalivaColors.orange,
                      size: 20,
                    ),
                    const SizedBox(width: 8),
                    Text(
                      l.text('sampleLabel'),
                      style: const TextStyle(
                        color: TalivaColors.forest,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  l.text('sampleDisclaimer'),
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                const SizedBox(height: 17),
                SectionHeading(title: l.text('popular')),
                const SizedBox(height: 12),
              ],
            ),
          ),
        ),
        SliverList.builder(
          itemCount: sampleExperiences.length,
          itemBuilder: (context, index) {
            final experience = sampleExperiences[index];
            return Card(
              margin: const EdgeInsets.fromLTRB(22, 0, 22, 12),
              child: ListTile(
                contentPadding: const EdgeInsets.all(12),
                leading: Container(
                  width: 54,
                  height: 54,
                  decoration: BoxDecoration(
                    color: TalivaColors.paleGreen,
                    borderRadius: BorderRadius.circular(15),
                  ),
                  child: Icon(experience.icon, color: TalivaColors.forest),
                ),
                title: Text(
                  experience.title,
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                subtitle: Text(
                  '${experience.location} · ${l.text('sampleLabel')}',
                ),
                isThreeLine: true,
              ),
            );
          },
        ),
        const SliverToBoxAdapter(child: SizedBox(height: 18)),
      ],
    );
  }

  Widget _destinationList(
    BuildContext context,
    AppLocalizations l,
    List<SampleDestination> items,
  ) {
    final saved = ref.watch(savedDestinationProvider);
    if (_tab == 2 && items.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(28),
          child: Text(l.text('savedEmpty'), textAlign: TextAlign.center),
        ),
      );
    }
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
      children: [
        Text(
          l.text('sampleDisclaimer'),
          style: Theme.of(context).textTheme.bodyMedium,
        ),
        const SizedBox(height: 16),
        for (final destination in items) ...[
          _destinationCard(
            context,
            destination,
            saved,
            width: double.infinity,
            horizontal: true,
          ),
          const SizedBox(height: 12),
        ],
      ],
    );
  }

  Widget _destinationCard(
    BuildContext context,
    SampleDestination destination,
    Set<String> saved, {
    required double width,
    bool horizontal = false,
  }) {
    final isSaved = saved.contains(destination.name);
    return SizedBox(
      width: width,
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: horizontal
            ? SizedBox(
                height: 140,
                child: Row(
                  children: [
                    SizedBox(
                      width: 130,
                      height: double.infinity,
                      child: PlaceImage(
                        color: destination.color,
                        imageUrl: destination.imageUrl,
                        icon: destination.icon,
                      ),
                    ),
                    Expanded(
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Text(
                              destination.name,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontWeight: FontWeight.w800,
                              ),
                            ),
                            const SizedBox(height: 5),
                            Text(
                              destination.region,
                              style: Theme.of(context).textTheme.bodySmall,
                            ),
                            Align(
                              alignment: Alignment.centerRight,
                              child: IconButton(
                                onPressed: () => _toggleSaved(destination.name),
                                icon: Icon(
                                  isSaved
                                      ? Icons.bookmark
                                      : Icons.bookmark_border,
                                  color: TalivaColors.forest,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              )
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SizedBox(
                    height: 144,
                    width: double.infinity,
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        PlaceImage(
                          color: destination.color,
                          imageUrl: destination.imageUrl,
                          icon: destination.icon,
                        ),
                        Positioned(
                          top: 8,
                          right: 8,
                          child: Material(
                            color: Colors.white.withValues(alpha: 0.92),
                            shape: const CircleBorder(),
                            child: IconButton(
                              onPressed: () => _toggleSaved(destination.name),
                              icon: Icon(
                                isSaved
                                    ? Icons.bookmark
                                    : Icons.bookmark_border,
                                color: TalivaColors.forest,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(14, 11, 14, 12),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          destination.name,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontWeight: FontWeight.w800),
                        ),
                        const SizedBox(height: 3),
                        Text(
                          destination.region,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
      ),
    );
  }

  void _toggleSaved(String name) {
    final notifier = ref.read(savedDestinationProvider.notifier);
    final next = {...notifier.state};
    next.contains(name) ? next.remove(name) : next.add(name);
    notifier.state = next;
  }

  Widget _profileBody(BuildContext context, AppLocalizations l) {
    final authenticated = ref.watch(authControllerProvider).isAuthenticated;
    return ListView(
      padding: const EdgeInsets.all(22),
      children: [
        CircleAvatar(
          radius: 34,
          backgroundColor: TalivaColors.paleGreen,
          child: Icon(
            Icons.person_rounded,
            size: 34,
            color: Theme.of(context).colorScheme.primary,
          ),
        ),
        const SizedBox(height: 14),
        Text(
          authenticated ? l.text('homeGreeting') : l.text('guestProfile'),
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: 22),
        if (authenticated)
          OutlinedButton.icon(
            onPressed: () async {
              await ref.read(authControllerProvider.notifier).signOut();
              if (context.mounted) context.go('/');
            },
            icon: const Icon(Icons.logout),
            label: Text(l.text('signOut')),
          )
        else
          FilledButton(
            onPressed: () => context.go('/login'),
            child: Text(l.text('signIn')),
          ),
      ],
    );
  }
}
