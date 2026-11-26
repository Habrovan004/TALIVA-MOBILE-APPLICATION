import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:taliva_mobile/core/network/api_failure.dart';

void main() {
  test('field validation details take precedence over generic API message', () {
    final request = RequestOptions(path: '/api/v1/auth/register/');
    final error = DioException(
      requestOptions: request,
      response: Response<dynamic>(
        requestOptions: request,
        statusCode: 400,
        data: {
          'code': 'validation_error',
          'message': 'The request contains invalid fields.',
          'fields': {
            'email': ['An account with this email already exists.'],
            'password': ['This password is too common.'],
          },
        },
      ),
    );

    final failure = ApiFailure.fromDio(error);

    expect(failure.statusCode, 400);
    expect(failure.code, 'validation_error');
    expect(
      failure.message,
      'Email: An account with this email already exists.\n'
      'Password: This password is too common.',
    );
    expect(failure.message,
        isNot(contains('The request contains invalid fields.')));
  });
}
