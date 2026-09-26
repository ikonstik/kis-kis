import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../screens/auth/login_screen.dart';
import '../screens/auth/register_screen.dart';
import '../screens/child/child_chat_screen.dart';
import '../screens/child/child_login_screen.dart';
import '../screens/parent/add_child_screen.dart';
import '../screens/parent/assignment_history_screen.dart';
import '../screens/parent/child_detail_screen.dart';
import '../screens/parent/child_history_screen.dart';
import '../screens/parent/parent_home_screen.dart';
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
      final firebaseUser = authService.currentFirebaseUser;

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

      if (firebaseUser != null && role == roleParent) {
        if (isWelcome || isAuth) return '/parent';
        return null;
      }

      if (isChildChat && (childSession == null || childSession.isExpired)) {
        return '/child/login';
      }

      if (!isWelcome && !isAuth && !isChildAuth && firebaseUser == null) {
        if (path.startsWith('/child')) return '/child/login';
        return '/';
      }

      return null;
    },
    routes: [
      GoRoute(path: '/', builder: (context, state) => const WelcomeScreen()),
      GoRoute(path: '/login', builder: (context, state) => const LoginScreen()),
      GoRoute(
        path: '/register',
        builder: (context, state) => const RegisterScreen(),
      ),
      GoRoute(
        path: '/parent',
        builder: (context, state) => const ParentHomeScreen(),
      ),
      GoRoute(
        path: '/parent/children/add',
        builder: (context, state) => const AddChildScreen(),
      ),
      GoRoute(
        path: '/parent/children/:childId',
        builder: (context, state) =>
            ChildDetailScreen(childId: state.pathParameters['childId']!),
      ),
      GoRoute(
        path: '/parent/children/:childId/history',
        builder: (context, state) =>
            ChildHistoryScreen(childId: state.pathParameters['childId']!),
      ),
      GoRoute(
        path: '/parent/children/:childId/assignments/:assignmentId',
        builder: (context, state) => AssignmentHistoryScreen(
          childId: state.pathParameters['childId']!,
          assignmentId: state.pathParameters['assignmentId']!,
        ),
      ),
      GoRoute(
        path: '/child/login',
        builder: (context, state) => const ChildLoginScreen(),
      ),
      GoRoute(
        path: '/child/chat',
        builder: (context, state) => const ChildChatScreen(),
      ),
    ],
  );
});
