import 'package:dio/dio.dart';

class ApiFailure implements Exception {
  const ApiFailure(this.message, {this.code, this.statusCode});

  final String message;
  final String? code;
  final int? statusCode;

  factory ApiFailure.fromDio(DioException error) {
    final data = error.response?.data;
    if (data is Map) {
      // TALIVA's DRF exception handler includes a generic top-level message
      // alongside field-specific details. Prefer the latter when present.
      final fields = data['fields'];
      final fieldMessage = fields is Map ? _formatFieldErrors(fields) : null;
      final message = fieldMessage ??
          data['message'] ??
          data['detail'] ??
          _flattenErrors(data);
      final code = data['code'];
      if (message is String && message.trim().isNotEmpty) {
        return ApiFailure(
          message,
          code: code is String ? code : null,
          statusCode: error.response?.statusCode,
        );
      }
    }

    final message = switch (error.type) {
      DioExceptionType.connectionTimeout ||
      DioExceptionType.receiveTimeout ||
      DioExceptionType.sendTimeout =>
        'The connection timed out. Please try again.',
      DioExceptionType.connectionError =>
        'Cannot reach TALIVA right now. Check your connection.',
      _ => 'Something went wrong. Please try again.',
    };
    return ApiFailure(message, statusCode: error.response?.statusCode);
  }

  static String? _formatFieldErrors(Map<dynamic, dynamic> fields) {
    final messages = <String>[];
    for (final entry in fields.entries) {
      final label = entry.key.toString().replaceAll('_', ' ');
      final detail = _flattenErrors({'error': entry.value});
      if (detail == null || detail.isEmpty) continue;
      if (label == 'non field errors' || label == 'error') {
        messages.add(detail);
      } else {
        messages.add('${_capitalize(label)}: $detail');
      }
    }
    return messages.isEmpty ? null : messages.join('\n');
  }

  static String _capitalize(String value) =>
      value.isEmpty ? value : '${value[0].toUpperCase()}${value.substring(1)}';

  static String? _flattenErrors(Map<dynamic, dynamic> data) {
    final messages = <String>[];
    for (final entry in data.entries) {
      final value = entry.value;
      if (value is List) {
        messages.addAll(value.whereType<String>());
      } else if (value is String) {
        messages.add(value);
      } else if (value is Map) {
        final nested = _flattenErrors(value);
        if (nested != null) messages.add(nested);
      }
    }
    return messages.isEmpty ? null : messages.join(' ');
  }

  @override
  String toString() => message;
}
