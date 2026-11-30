# TALIVA Customer App

Flutter foundation for TALIVA's Android-first customer application. It uses the existing starter project and a feature-oriented `lib/` structure.

## Local development

Install Flutter and Android Studio with an Android SDK and JDK, then run from this directory:

```powershell
flutter pub get
flutter analyze
flutter test
flutter run
```

The default API URL targets Django running on the Android emulator at `http://10.0.2.2:8000/api/v1/`. A debug-only Android manifest enables this local cleartext connection; release builds should use HTTPS. Override the API URL without editing source:

```powershell
flutter run --dart-define=TALIVA_API_BASE_URL=http://10.0.2.2:8000/api/v1/
```

Use an HTTPS URL for non-emulator or production deployments.

## Backend integration status

- Sign-in calls `POST auth/mobile/token/`; refresh calls `POST auth/mobile/token/refresh/`; logout calls `POST auth/mobile/token/logout/`.
- Registration calls `POST auth/register/`; the API accepts email and password, creates an inactive CUSTOMER account, and requires email activation. The app shows activation-pending instructions and supports resend. The screen states that name and phone are not submitted or saved by the current API.
- Activation links use the `taliva:///activate?token=...` Android deep link and are confirmed with `POST auth/activate/`. Resend uses `POST auth/activate/resend/`.
- The backend's default console email backend writes email messages to the backend terminal instead of delivering them. Configure SMTP environment variables for inbox delivery.
- Password reset calls `POST auth/password-reset/`.
- Listing data is not connected to the home screen yet. Destination and experience cards are local sample inspiration, not verified listings and not bookable tours.
- Access and refresh tokens are stored with Flutter Secure Storage. API errors are handled centrally by the Dio client.

## Android toolchain

The repository's mobile starter did not contain an `android/` platform directory. Android project generation must be run once with a writable Flutter SDK installation (`flutter create --platforms android --project-name taliva_mobile .`). The current development container cannot write Flutter's SDK cache lock under `C:\src\flutter\bin\cache`, and Android build verification also requires a working Java/Gradle toolchain.

## Image credits

The two remote inspiration photos include attribution in `lib/features/home/data/sample_destinations.dart`: Mount Kilimanjaro by Tish Madesh (CC0) and Serengeti landscape by Richard Mortel (CC BY 2.0). Other destinations use branded gradient illustrations. Replace remote sample imagery with approved, locally managed assets before production.
