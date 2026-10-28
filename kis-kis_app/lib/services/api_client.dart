import 'dart:convert';

import 'package:http/http.dart' as http;

import '../config/api_config.dart';
import '../models/api_exception.dart';

class ApiClient {
  ApiClient({http.Client? client}) : _client = client ?? http.Client();

  final http.Client _client;

  Future<Map<String, dynamic>> get(
    String path, {
    String? token,
    Map<String, String>? query,
  }) async {
    final uri = _uri(path, query);
    final response = await _client.get(uri, headers: _headers(token));
    return _decode(response);
  }

  Future<Map<String, dynamic>> post(
    String path, {
    String? token,
    Map<String, dynamic>? body,
    Map<String, String>? query,
  }) async {
    final uri = _uri(path, query);
    final response = await _client.post(
      uri,
      headers: _headers(token),
      body: body == null ? null : jsonEncode(body),
    );
    return _decode(response);
  }

  Future<Map<String, dynamic>> patch(
    String path, {
    String? token,
    Map<String, dynamic>? body,
  }) async {
    final uri = _uri(path);
    final response = await _client.patch(
      uri,
      headers: _headers(token),
      body: body == null ? null : jsonEncode(body),
    );
    return _decode(response);
  }

  Future<void> delete(
    String path, {
    String? token,
    Map<String, String>? query,
  }) async {
    final uri = _uri(path, query);
    final response = await _client.delete(uri, headers: _headers(token));
    if (response.statusCode == 204) return;
    _decode(response);
  }

  Stream<Map<String, dynamic>> postStream(
    String path, {
    String? token,
    required Map<String, dynamic> body,
  }) async* {
    final request = http.Request('POST', _uri(path));
    request.headers.addAll(_headers(token));
    request.headers['Accept'] = 'text/event-stream';
    request.body = jsonEncode(body);

    final response = await _client.send(request);
    if (response.statusCode >= 400) {
      final text = await response.stream.bytesToString();
      throw _errorFromBody(response.statusCode, text);
    }

    await for (final chunk in response.stream.transform(utf8.decoder)) {
      for (final line in chunk.split('\n')) {
        if (!line.startsWith('data: ')) continue;
        final payload = line.substring(6).trim();
        if (payload.isEmpty) continue;
        yield jsonDecode(payload) as Map<String, dynamic>;
      }
    }
  }

  Uri _uri(String path, [Map<String, String>? query]) {
    final normalized = path.startsWith('/') ? path : '/$path';
    return Uri.parse(
      '${ApiConfig.apiUrl}$normalized',
    ).replace(queryParameters: query?.isEmpty == true ? null : query);
  }

  Map<String, String> _headers(String? token) {
    final headers = <String, String>{
      'Content-Type': 'application/json',
    };
    if (token != null && token.isNotEmpty) {
      headers['Authorization'] = 'Bearer $token';
    }
    return headers;
  }

  Map<String, dynamic> _decode(http.Response response) {
    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (response.body.isEmpty) return {};
      return jsonDecode(response.body) as Map<String, dynamic>;
    }
    throw _errorFromBody(response.statusCode, response.body);
  }

  ApiException _errorFromBody(int statusCode, String body) {
    if (statusCode == 429) {
      return ApiException(
        'Слишком много запросов. Подождите немного и попробуйте снова.',
        statusCode: statusCode,
      );
    }

    try {
      final json = jsonDecode(body) as Map<String, dynamic>;
      final detail = json['detail'];
      if (detail is String) {
        return ApiException(detail, statusCode: statusCode);
      }
      if (detail is List && detail.isNotEmpty) {
        final first = detail.first;
        if (first is Map && first['msg'] != null) {
          return ApiException(first['msg'].toString(), statusCode: statusCode);
        }
      }
    } catch (_) {}
    return ApiException('Ошибка сервера ($statusCode)', statusCode: statusCode);
  }

  void dispose() => _client.close();
}
