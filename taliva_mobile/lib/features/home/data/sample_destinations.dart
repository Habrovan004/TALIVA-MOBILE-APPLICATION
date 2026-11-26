import 'package:flutter/material.dart';

class SampleDestination {
  const SampleDestination({
    required this.name,
    required this.region,
    required this.icon,
    required this.color,
    this.imageUrl,
    this.imageCredit,
  });

  final String name;
  final String region;
  final IconData icon;
  final Color color;
  final String? imageUrl;
  final String? imageCredit;
}

const sampleDestinations = <SampleDestination>[
  SampleDestination(
    name: 'Mount Kilimanjaro',
    region: 'Kilimanjaro',
    icon: Icons.landscape_rounded,
    color: Color(0xFF56786A),
    imageUrl:
        'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f7/View_of_Mt._Kilimanjaro.jpg/1280px-View_of_Mt._Kilimanjaro.jpg',
    imageCredit: 'Photo: Tish Madesh - CC0',
  ),
  SampleDestination(
    name: 'Serengeti National Park',
    region: 'Mara',
    icon: Icons.wb_sunny_rounded,
    color: Color(0xFFB27646),
    imageUrl:
        'https://upload.wikimedia.org/wikipedia/commons/thumb/c/cf/Serengeti_landscape_%281%29_%2828598735246%29.jpg/960px-Serengeti_landscape_%281%29_%2828598735246%29.jpg',
    imageCredit: 'Photo: Richard Mortel - CC BY 2.0',
  ),
  SampleDestination(
    name: 'Ngorongoro Conservation Area',
    region: 'Arusha',
    icon: Icons.terrain_rounded,
    color: Color(0xFF6E8263),
  ),
  SampleDestination(
    name: 'Tarangire National Park',
    region: 'Manyara',
    icon: Icons.park_rounded,
    color: Color(0xFFA4774E),
  ),
  SampleDestination(
    name: 'Lake Manyara',
    region: 'Manyara',
    icon: Icons.water_rounded,
    color: Color(0xFF638B88),
  ),
  SampleDestination(
    name: 'Arusha National Park',
    region: 'Arusha',
    icon: Icons.forest_rounded,
    color: Color(0xFF567C63),
  ),
];

class SampleExperience {
  const SampleExperience({
    required this.title,
    required this.location,
    required this.icon,
  });

  final String title;
  final String location;
  final IconData icon;
}

const sampleExperiences = <SampleExperience>[
  SampleExperience(
    title: 'A slower morning in the highlands',
    location: 'Kilimanjaro region',
    icon: Icons.wb_twilight_rounded,
  ),
  SampleExperience(
    title: 'Golden light across the plains',
    location: 'Serengeti region',
    icon: Icons.sunny_snowing,
  ),
  SampleExperience(
    title: 'Forest paths and crater views',
    location: 'Arusha region',
    icon: Icons.hiking_rounded,
  ),
];
