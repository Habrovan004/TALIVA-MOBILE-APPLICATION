import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

class AppLocalizations {
  const AppLocalizations(this.locale);

  final Locale locale;

  static const supportedLocales = [Locale('en'), Locale('sw')];

  static const _english = <String, String>{
    'tagline': 'Discover Tanzania. Travel Your Way.',
    'welcomeTitle': 'Tanzania,\nyour way.',
    'welcomeBody':
        'Find meaningful journeys with local knowledge at the heart.',
    'signIn': 'Sign in',
    'createAccount': 'Create account',
    'continueAsGuest': 'Explore as a guest',
    'takeTour': 'Take a quick tour',
    'language': 'Language',
    'english': 'English',
    'swahili': 'Kiswahili',
    'skip': 'Skip',
    'next': 'Next',
    'getStarted': 'Get started',
    'onboard1Title': 'Find your kind of wild',
    'onboard1Body':
        'From open savannah to the roof of Africa, start with what moves you.',
    'onboard2Title': 'Travel with local insight',
    'onboard2Body':
        'Discover experiences shaped by people who know these places best.',
    'onboard3Title': 'Make the journey yours',
    'onboard3Body':
        'Send a booking request and keep your travel plans together.',
    'loginTitle': 'Welcome back',
    'loginSubtitle': 'Sign in to continue exploring.',
    'email': 'Email address',
    'password': 'Password',
    'confirmPassword': 'Confirm password',
    'confirmPasswordRequired': 'Confirm your password.',
    'fullName': 'Full name',
    'phone': 'Phone number',
    'forgotPassword': 'Forgot password?',
    'noAccount': 'New to TALIVA?',
    'alreadyAccount': 'Already have an account?',
    'register': 'Create account',
    'termsAccept': 'I agree to the terms and privacy policy',
    'resetTitle': 'Reset your password',
    'resetBody':
        'Enter your email and we’ll send reset instructions if an active account matches.',
    'sendInstructions': 'Send instructions',
    'resetSent':
        'If an active account matches that email, reset instructions were sent.',
    'homeGreeting': 'Habari',
    'homeHeadline': 'Where will\nyou wander?',
    'searchHint': 'Search places and experiences',
    'featured': 'Places to begin',
    'popular': 'Made for your next story',
    'seeAll': 'See all',
    'sampleLabel': 'Sample inspiration',
    'sampleDisclaimer':
        'Preview destinations only. No sample tours are bookable.',
    'home': 'Home',
    'explore': 'Explore',
    'saved': 'Saved',
    'profile': 'Profile',
    'exploreTitle': 'Explore Tanzania',
    'savedTitle': 'Your saved places',
    'savedEmpty': 'Save a destination to find it here.',
    'profileTitle': 'Your travel space',
    'guestProfile': 'Sign in to manage bookings and preferences.',
    'continue': 'Continue',
    'signOut': 'Sign out',
    'nameRequired': 'Enter your name.',
    'emailInvalid': 'Enter a valid email address.',
    'passwordRequired': 'Enter your password.',
    'passwordShort': 'Use at least 8 characters.',
    'passwordMismatch': 'Passwords do not match.',
    'phoneRequired': 'Enter your phone number.',
    'termsRequired': 'Please accept the terms to continue.',
    'networkNote': 'Your account will need email activation before sign-in.',
    'registrationFieldsNote':
        'Account creation sends only email and password. Your name and phone are not sent or saved yet.',
    'activationPendingTitle': 'Check your email',
    'activationPendingBody':
        'We created your customer account for this email address:',
    'activationPendingInstructions':
        'Open the activation message on this Android device to verify your email and activate your account.',
    'activationSpamHint': 'If it is not in your inbox, check your spam folder.',
    'activationConsoleOnly':
        'This development setup does not deliver email to an inbox. Configure an SMTP provider, then request another activation email.',
    'activationDeliveryFailed':
        'Your account was created, but the activation email could not be delivered. You can request another email below.',
    'resendActivation': 'Resend activation email',
    'activationResendProcessed':
        'If this email belongs to an account awaiting activation and delivery is available, instructions will be sent.',
    'activationVerifying': 'Verifying your email…',
    'activationSuccessTitle': 'Email verified',
    'activationSuccessBody':
        'Your TALIVA customer account is now active. Sign in to continue.',
    'activationFailureTitle': 'Activation link unavailable',
    'activationFailureBody':
        'This link is invalid, expired, or has already been used. Request a new activation email and try again.',
    'activationRetry': 'Try again',
    'backToSignIn': 'Back to sign in',
    'loginActivationNeeded':
        'Activate your account from the email we sent before signing in.',
  };

  static const _swahili = <String, String>{
    'tagline': 'Gundua Tanzania. Safiri kwa namna yako.',
    'welcomeTitle': 'Tanzania,\nkwa namna yako.',
    'welcomeBody': 'Safari zenye maana, zikiongozwa na maarifa ya wenyeji.',
    'signIn': 'Ingia',
    'createAccount': 'Fungua akaunti',
    'continueAsGuest': 'Endelea kuchunguza',
    'takeTour': 'Tazama mwongozo mfupi',
    'language': 'Lugha',
    'english': 'Kiingereza',
    'swahili': 'Kiswahili',
    'skip': 'Ruka',
    'next': 'Endelea',
    'getStarted': 'Anza',
    'onboard1Title': 'Chagua safari yako',
    'onboard1Body':
        'Kuanzia savana hadi kilele cha Afrika, anza na unachokipenda.',
    'onboard2Title': 'Safiri kwa maarifa ya wenyeji',
    'onboard2Body': 'Gundua uzoefu unaoongozwa na wanaoyajua maeneo haya.',
    'onboard3Title': 'Safari iwe yako',
    'onboard3Body': 'Tuma ombi la safari na weka mipango yako pamoja.',
    'loginTitle': 'Karibu tena',
    'loginSubtitle': 'Ingia ili uendelee kugundua.',
    'email': 'Barua pepe',
    'password': 'Nenosiri',
    'confirmPassword': 'Thibitisha nenosiri',
    'confirmPasswordRequired': 'Thibitisha nenosiri lako.',
    'fullName': 'Jina kamili',
    'phone': 'Namba ya simu',
    'forgotPassword': 'Umesahau nenosiri?',
    'noAccount': 'Mpya TALIVA?',
    'alreadyAccount': 'Una akaunti tayari?',
    'register': 'Fungua akaunti',
    'termsAccept': 'Ninakubali masharti na sera ya faragha',
    'resetTitle': 'Badilisha nenosiri',
    'resetBody': 'Weka barua pepe. Maelekezo yatatumwa ikiwa akaunti hai ipo.',
    'sendInstructions': 'Tuma maelekezo',
    'resetSent': 'Ikiwa akaunti hai ipo, maelekezo yametumwa.',
    'homeGreeting': 'Habari',
    'homeHeadline': 'Safari yako\niitakupeleka wapi?',
    'searchHint': 'Tafuta maeneo na uzoefu',
    'featured': 'Anza hapa',
    'popular': 'Hadithi yako inayofuata',
    'seeAll': 'Tazama yote',
    'sampleLabel': 'Mawazo ya mfano',
    'sampleDisclaimer':
        'Maeneo ya kuhamasisha tu. Ziara za mfano haziwezi kuwekewa nafasi.',
    'home': 'Nyumbani',
    'explore': 'Gundua',
    'saved': 'Zilizohifadhiwa',
    'profile': 'Wasifu',
    'exploreTitle': 'Gundua Tanzania',
    'savedTitle': 'Maeneo yako uliyohifadhi',
    'savedEmpty': 'Hifadhi eneo ili lionekane hapa.',
    'profileTitle': 'Nafasi yako ya safari',
    'guestProfile': 'Ingia ili kusimamia nafasi na mapendeleo.',
    'continue': 'Endelea',
    'signOut': 'Toka',
    'nameRequired': 'Weka jina lako.',
    'emailInvalid': 'Weka barua pepe sahihi.',
    'passwordRequired': 'Weka nenosiri.',
    'passwordShort': 'Tumia angalau herufi 8.',
    'passwordMismatch': 'Nenosiri hazifanani.',
    'phoneRequired': 'Weka namba yako ya simu.',
    'termsRequired': 'Kubali masharti ili kuendelea.',
    'networkNote':
        'Akaunti itahitaji uthibitisho wa barua pepe kabla ya kuingia.',
    'registrationFieldsNote':
        'Kufungua akaunti hutuma barua pepe na nenosiri pekee. Jina na simu hazitumwi wala kuhifadhiwa kwa sasa.',
    'activationPendingTitle': 'Angalia barua pepe yako',
    'activationPendingBody':
        'Akaunti yako ya mteja imeundwa kwa anwani hii ya barua pepe:',
    'activationPendingInstructions':
        'Fungua ujumbe wa uthibitisho kwenye simu hii ya Android ili kuthibitisha barua pepe na kuwezesha akaunti.',
    'activationSpamHint': 'Usipoona ujumbe, angalia folda ya barua taka.',
    'activationConsoleOnly':
        'Mipangilio hii ya uendelezaji haitumi barua pepe kwenye kikasha. Sanidi SMTP kisha uombe barua pepe nyingine ya uthibitisho.',
    'activationDeliveryFailed':
        'Akaunti yako imeundwa lakini barua pepe ya uthibitisho haikutumwa. Unaweza kuomba itumwe tena hapa chini.',
    'resendActivation': 'Tuma tena barua pepe ya uthibitisho',
    'activationResendProcessed':
        'Ikiwa barua pepe hii inahusiana na akaunti inayosubiri uthibitisho na huduma inapatikana, maelekezo yatatumwa.',
    'activationVerifying': 'Inathibitisha barua pepe…',
    'activationSuccessTitle': 'Barua pepe imethibitishwa',
    'activationSuccessBody':
        'Akaunti yako ya TALIVA imewezeshwa. Ingia ili uendelee.',
    'activationFailureTitle': 'Kiungo cha uthibitisho hakipatikani',
    'activationFailureBody':
        'Kiungo si sahihi, muda wake umeisha, au tayari kimetumika. Omba barua pepe mpya ya uthibitisho ujaribu tena.',
    'activationRetry': 'Jaribu tena',
    'backToSignIn': 'Rudi kuingia',
    'loginActivationNeeded':
        'Thibitisha akaunti yako kupitia barua pepe tuliyotuma kabla ya kuingia.',
  };

  String text(String key) =>
      (locale.languageCode == 'sw' ? _swahili : _english)[key] ?? key;

  static const delegate = _AppLocalizationsDelegate();

  static AppLocalizations of(BuildContext context) =>
      Localizations.of<AppLocalizations>(context, AppLocalizations)!;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  bool isSupported(Locale locale) =>
      const ['en', 'sw'].contains(locale.languageCode);

  @override
  Future<AppLocalizations> load(Locale locale) =>
      SynchronousFuture(AppLocalizations(locale));

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}
