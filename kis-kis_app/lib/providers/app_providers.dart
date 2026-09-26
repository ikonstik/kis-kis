import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/child.dart';
import '../models/user.dart';
import '../services/auth_service.dart';
import '../services/child_session_service.dart';
import '../services/parent_service.dart';

final appUserProvider = FutureProvider<AppUser?>((ref) async {
  final firebaseUser = ref.watch(authServiceProvider).currentFirebaseUser;
  if (firebaseUser == null) return null;
  return ref.watch(authServiceProvider).fetchOrCreateUser();
});

final childrenProvider = AsyncNotifierProvider<ChildrenNotifier, List<Child>>(
  ChildrenNotifier.new,
);

class ChildrenNotifier extends AsyncNotifier<List<Child>> {
  @override
  Future<List<Child>> build() async {
    final user = ref.watch(authServiceProvider).currentFirebaseUser;
    if (user == null) return [];
    return ref.watch(parentServiceProvider).fetchChildren();
  }

  Future<void> refresh() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(
      () => ref.read(parentServiceProvider).fetchChildren(),
    );
  }

  Future<Child> addChild({
    required String name,
    int? grade,
    String avatarType = 'cat',
    String contentFilterMode = 'school',
    String? customContentRule,
  }) async {
    final child = await ref
        .read(parentServiceProvider)
        .createChild(
          name: name,
          grade: grade,
          avatarType: avatarType,
          contentFilterMode: contentFilterMode,
          customContentRule: customContentRule,
        );
    await refresh();
    return child;
  }

  Future<Child> updateChildContentFilter({
    required String childId,
    required String contentFilterMode,
    String? customContentRule,
  }) async {
    final child = await ref
        .read(parentServiceProvider)
        .updateChild(
          childId,
          contentFilterMode: contentFilterMode,
          customContentRule: customContentRule,
        );
    await refresh();
    return child;
  }

  Future<void> removeChild(String childId) async {
    await ref.read(parentServiceProvider).deleteChild(childId);
    await refresh();
  }
}

final childSessionProvider = FutureProvider<ChildSession?>((ref) async {
  return ref.watch(childSessionServiceProvider).loadSession();
});
