import 'dart:convert';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:kis_kis_app/services/api_client.dart';
import 'package:kis_kis_app/services/auth_service.dart';
import 'package:kis_kis_app/services/chat_service.dart';
import 'package:kis_kis_app/services/child_session_service.dart';

void main() {
  test('uses snake_case progress and skip assignment contracts', () async {
    final requests = <http.Request>[];
    final apiClient = ApiClient(
      client: MockClient((request) async {
        requests.add(request);
        if (request.method == 'GET') {
          return http.Response.bytes(
            utf8.encode(
              jsonEncode({
                'attempts': 3,
                'can_skip': true,
                'task_position': 1,
                'tasks_total': 2,
              }),
            ),
            200,
            headers: {'content-type': 'application/json; charset=utf-8'},
          );
        }
        return http.Response.bytes(
          utf8.encode(
            jsonEncode({
              'reply': 'Следующая задача',
              'progress': {
                'attempts': 0,
                'can_skip': false,
                'task_position': 2,
                'tasks_total': 2,
              },
            }),
          ),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }),
    );
    addTearDown(apiClient.dispose);
    final service = ChatService(
      apiClient: apiClient,
      authService: _FakeAuthService(),
      childSessionService: _FakeChildSessionService(),
    );

    final progress = await service.fetchAssignmentProgress(
      sessionId: 'session-1',
      childId: 'child-1',
    );
    final skipped = await service.skipAssignmentTask(
      sessionId: 'session-1',
      childId: 'child-1',
    );

    expect(progress.canSkip, isTrue);
    expect(skipped.progress.taskPosition, 2);
    expect(requests[0].url.path, '/api/v1/chat/assignments/session-1/progress');
    expect(requests[0].url.queryParameters, {'child_id': 'child-1'});
    expect(requests[1].url.path, '/api/v1/chat/assignments/session-1/skip');
    expect(jsonDecode(requests[1].body), {'child_id': 'child-1'});
    expect(
      requests.every(
        (request) => request.headers['authorization'] == 'Bearer child-token',
      ),
      isTrue,
    );
  });
}

class _FakeAuthService implements AuthService {
  @override
  User? get currentFirebaseUser => null;

  @override
  Future<String> getFirebaseIdToken({bool forceRefresh = false}) async {
    return 'parent-token';
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeChildSessionService implements ChildSessionService {
  @override
  Future<ChildSession?> loadSession() async {
    return ChildSession(
      childId: 'child-1',
      accessToken: 'child-token',
      expiresAt: DateTime.now().add(const Duration(hours: 1)),
    );
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}
