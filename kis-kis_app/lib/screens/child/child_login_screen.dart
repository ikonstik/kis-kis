import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../services/child_session_service.dart';
import '../../theme/app_colors.dart';
import '../../widgets/appear.dart';
import '../../widgets/cat_avatar.dart';

class ChildLoginScreen extends ConsumerStatefulWidget {
  const ChildLoginScreen({super.key});

  @override
  ConsumerState<ChildLoginScreen> createState() => _ChildLoginScreenState();
}

class _ChildLoginScreenState extends ConsumerState<ChildLoginScreen> {
  final _tokenController = TextEditingController();
  bool _isLoading = false;
  String? _error;
  AvatarState _avatarState = AvatarState.idle;
  bool _avatarReady = !CatAvatar.riveEnabled;

  @override
  void dispose() {
    _tokenController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final token = _tokenController.text.trim();
    if (token.isEmpty) {
      setState(() => _error = 'Вставьте токен от родителя');
      return;
    }

    setState(() {
      _isLoading = true;
      _error = null;
      _avatarState = AvatarState.idle;
    });

    try {
      await ref
          .read(childSessionServiceProvider)
          .saveChildSessionFromToken(token);
      if (!mounted) return;
      setState(() => _avatarState = AvatarState.happy);
      await Future<void>.delayed(const Duration(milliseconds: 650));
      if (mounted) context.go('/child/chat');
    } catch (e) {
      setState(() {
        _error = 'Некорректный токен: $e';
        _avatarState = AvatarState.idle;
      });
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Вход для ребёнка')),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: IgnorePointer(
            ignoring: !_avatarReady,
            child: AnimatedOpacity(
              opacity: _avatarReady ? 1 : 0,
              duration: const Duration(milliseconds: 180),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Appear(
                    child: Text(
                      'Попроси родителя выдать токен в его приложении и вставь его сюда.',
                      style: TextStyle(
                        color: AppColors.cocoaMuted,
                        height: 1.4,
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  TextField(
                    controller: _tokenController,
                    maxLines: 4,
                    decoration: const InputDecoration(
                      labelText: 'Токен доступа',
                      alignLabelWithHint: true,
                    ),
                  ),
                  if (_error != null) ...[
                    const SizedBox(height: 12),
                    Text(_error!, style: const TextStyle(color: Colors.red)),
                  ],
                  const SizedBox(height: 16),
                  ElevatedButton(
                    onPressed: _isLoading ? null : _submit,
                    child: _isLoading
                        ? const SizedBox(
                            height: 20,
                            width: 20,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Text('Войти'),
                  ),
                  TextButton(
                    onPressed: () => context.go('/'),
                    child: const Text('Назад'),
                  ),
                  const SizedBox(height: 16),
                  Expanded(
                    child: CatAvatar(
                      state: _avatarState,
                      expand: true,
                      enableManualGestures: true,
                      onReady: () {
                        if (mounted && !_avatarReady) {
                          setState(() => _avatarReady = true);
                        }
                      },
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
