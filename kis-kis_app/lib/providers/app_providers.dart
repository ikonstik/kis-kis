import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/child.dart';
import '../models/user.dart';
import '../services/auth_service.dart';
import '../services/child_session_service.dart';
import '../services/parent_service.dart';

final appUserProvider = FutureProvider<AppUser?>((ref) async {
  final auth = ref.watch(authServiceProvider);
  if (!await auth.hasParentSession()) return null;
  return auth.fetchCurrentUser();
});

final childrenProvider = AsyncNotifierProvider<ChildrenNotifier, List<Child>>(
  ChildrenNotifier.new,
);

class ChildrenNotifier extends AsyncNotifier<List<Child>> {
  @override
  Future<List<Child>> build() async {
    final hasParent = await ref.watch(authServiceProvider).hasParentSession();
    if (!hasParent) return [];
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
    String teachingProfile = 'mentor',
    String safetyLevel = 'standard',
    String? customInstructions,
  }) async {
    final child = await ref
        .read(parentServiceProvider)
        .createChild(
          name: name,
          grade: grade,
          avatarType: avatarType,
          teachingProfile: teachingProfile,
          safetyLevel: safetyLevel,
          customInstructions: customInstructions,
        );
    await refresh();
    return child;
  }

  Future<Child> updateChildSettings({
    required String childId,
    required String teachingProfile,
    required String safetyLevel,
    String? customInstructions,
  }) async {
    final child = await ref
        .read(parentServiceProvider)
        .updateChildSettings(
          childId,
          teachingProfile: teachingProfile,
          safetyLevel: safetyLevel,
          customInstructions: customInstructions,
        );
    await refresh();
    return child;
  }

  Future<Child> setJournalConsent({
    required String childId,
    required bool granted,
  }) async {
    final child = await ref
        .read(parentServiceProvider)
        .updateChild(childId, journalConsent: granted);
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
