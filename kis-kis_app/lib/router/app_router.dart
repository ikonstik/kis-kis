import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'page_transitions.dart';
import '../providers/experiment_version.dart';

import '../screens/auth/login_screen.dart';
import '../screens/auth/register_screen.dart';
import '../screens/child/child_chat_screen.dart';
import '../screens/child/child_login_screen.dart';
import '../screens/parent/add_child_screen.dart';
import '../screens/parent/assignment_history_screen.dart';
import '../screens/parent/create_assignment_screen.dart';
import '../screens/parent/child_detail_screen.dart';
import '../screens/parent/child_history_screen.dart';
import '../screens/parent/parent_home_screen.dart';
import '../screens/parent/privacy_screen.dart';
import '../screens/parent/safety_journal_screen.dart';
import '../screens/welcome_screen.dart';
import '../services/auth_service.dart';
import '../services/child_session_service.dart';

Future<T?> _readWithTimeout<T>(Future<T> future) async {
  try {
    return await future.timeout(const Duration(seconds: 2));
  } on TimeoutException {
    return null;
  } catch (_) {
    return null;
  }
}

final appRouterProvider = Provider<GoRouter>((ref) {
  return GoRouter(
    initialLocation: '/',
    redirect: (context, state) async {
      final path = state.matchedLocation;
      final authService = ref.read(authServiceProvider);
      final childSessionService = ref.read(childSessionServiceProvider);

      final role = await _readWithTimeout(authService.loadRole());
      final childSession = await _readWithTimeout(
        childSessionService.loadSession(),
      );
      final hasParent = await _readWithTimeout(authService.hasParentSession());

      final isWelcome = path == '/';
      final isAuth = path == '/login' || path == '/register';
      final isChildAuth = path == '/child/login';
      final isChildChat = path == '/child/chat';

      if (role == roleChild &&
          childSession != null &&
          !childSession.isExpired) {
        if (isWelcome || isAuth || isChildAuth) return '/child/chat';
        return null;
      }

      if (hasParent == true && role == roleParent) {
        if (isWelcome || isAuth) return '/parent';
        final version = ref.read(experimentVersionProvider);
        final childId = state.pathParameters['childId'];
        if (childId != null &&
            ((!version.showsHistory && path.endsWith('/history')) ||
                (version.isExperiment && path.contains('/assignments/')))) {
          return '/parent/children/$childId';
        }
        return null;
      }

      if (isChildChat && (childSession == null || childSession.isExpired)) {
        return '/child/login';
      }

      if (!isWelcome && !isAuth && !isChildAuth && hasParent != true) {
        if (path.startsWith('/child')) return '/child/login';
        return '/';
      }

      return null;
    },
    routes: [
      GoRoute(
        path: '/',
        pageBuilder: (context, state) =>
            fadeSlidePage(state: state, child: const WelcomeScreen()),
      ),
      GoRoute(
        path: '/login',
        pageBuilder: (context, state) =>
            fadeSlidePage(state: state, child: const LoginScreen()),
      ),
      GoRoute(
        path: '/register',
        pageBuilder: (context, state) =>
            fadeSlidePage(state: state, child: const RegisterScreen()),
      ),
      GoRoute(
        path: '/parent',
        pageBuilder: (context, state) =>
            fadeSlidePage(state: state, child: const ParentHomeScreen()),
      ),
      GoRoute(
        path: '/parent/privacy',
        pageBuilder: (context, state) =>
            fadeSlidePage(state: state, child: const PrivacyScreen()),
      ),
      GoRoute(
        path: '/parent/children/add',
        pageBuilder: (context, state) =>
            fadeSlidePage(state: state, child: const AddChildScreen()),
      ),
      GoRoute(
        path: '/parent/children/:childId',
        pageBuilder: (context, state) => fadeSlidePage(
          state: state,
          child: ChildDetailScreen(childId: state.pathParameters['childId']!),
        ),
      ),
      GoRoute(
        path: '/parent/children/:childId/history',
        pageBuilder: (context, state) => fadeSlidePage(
          state: state,
          child: ChildHistoryScreen(childId: state.pathParameters['childId']!),
        ),
      ),
      GoRoute(
        path: '/parent/children/:childId/safety-events',
        pageBuilder: (context, state) => fadeSlidePage(
          state: state,
          child: SafetyJournalScreen(childId: state.pathParameters['childId']!),
        ),
      ),
      GoRoute(
        path: '/parent/children/:childId/assignments/new',
        pageBuilder: (context, state) {
          final extra = state.extra as Map<String, dynamic>? ?? {};
          return fadeSlidePage(
            state: state,
            child: CreateAssignmentScreen(
              childId: state.pathParameters['childId']!,
              sessionId: extra['sessionId'] as String? ?? '',
              sessionTitle: extra['sessionTitle'] as String? ?? 'Чат',
            ),
          );
        },
      ),
      GoRoute(
        path: '/parent/children/:childId/assignments/:assignmentId',
        pageBuilder: (context, state) => fadeSlidePage(
          state: state,
          child: AssignmentHistoryScreen(
            childId: state.pathParameters['childId']!,
            assignmentId: state.pathParameters['assignmentId']!,
          ),
        ),
      ),
      GoRoute(
        path: '/child/login',
        pageBuilder: (context, state) =>
            fadeSlidePage(state: state, child: const ChildLoginScreen()),
      ),
      GoRoute(
        path: '/child/chat',
        pageBuilder: (context, state) =>
            fadeSlidePage(state: state, child: const ChildChatScreen()),
      ),
    ],
  );
});
