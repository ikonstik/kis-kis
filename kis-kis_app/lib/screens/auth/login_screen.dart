import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../services/auth_service.dart';
import '../../theme/app_colors.dart';
import '../../widgets/appear.dart';
import '../../widgets/auth_field_decoration.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _isLoading = false;
  String? _error;

  final _emailFocusNode = FocusNode();
  final _passwordFocusNode = FocusNode();

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    _emailFocusNode.dispose();
    _passwordFocusNode.dispose();
    super.dispose();
  }

  void _fieldFocusChange(
    BuildContext context,
    FocusNode current,
    FocusNode next,
  ) {
    current.unfocus();
    FocusScope.of(context).requestFocus(next);
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final auth = ref.read(authServiceProvider);
      await auth.signIn(_emailController.text, _passwordController.text);
      await auth.fetchOrCreateUser();
      await auth.saveRole(roleParent);
      if (mounted) context.go('/parent');
    } on FirebaseAuthException catch (e) {
      setState(() => _error = _mapFirebaseError(e));
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  String _mapFirebaseError(FirebaseAuthException e) {
    return switch (e.code) {
      'user-not-found' ||
      'wrong-password' ||
      'invalid-credential' => 'Неверный email или пароль',
      'invalid-email' => 'Некорректный email',
      _ => e.message ?? 'Ошибка входа',
    };
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Вход для родителя')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Appear(
                  child: Text(
                    'С возвращением',
                    style: TextStyle(
                      fontSize: 26,
                      fontWeight: FontWeight.w800,
                      color: AppColors.cocoa,
                    ),
                  ),
                ),
                const SizedBox(height: 6),
                const Appear(
                  index: 1,
                  child: Text(
                    'Войдите, чтобы смотреть прогресс и настройки ребёнка.',
                    style: TextStyle(color: AppColors.cocoaMuted, height: 1.4),
                  ),
                ),
                const SizedBox(height: 24),
                Appear(
                  index: 2,
                  child: TextFormField(
                    focusNode: _emailFocusNode,
                    autofocus: true,
                    onFieldSubmitted: (_) => _fieldFocusChange(
                      context,
                      _emailFocusNode,
                      _passwordFocusNode,
                    ),
                    controller: _emailController,
                    keyboardType: TextInputType.emailAddress,
                    decoration: authFieldDecoration(
                      labelText: 'Email',
                      prefixIcon: Icons.email,
                      onClear: () => _emailController.clear(),
                    ),
                    validator: (v) =>
                        v == null || v.trim().isEmpty ? 'Введите email' : null,
                  ),
                ),
                const SizedBox(height: 12),
                Appear(
                  index: 3,
                  child: TextFormField(
                    focusNode: _passwordFocusNode,
                    onFieldSubmitted: (_) => _submit(),
                    controller: _passwordController,
                    obscureText: true,
                    decoration: authFieldDecoration(
                      labelText: 'Пароль',
                      prefixIcon: Icons.lock,
                      onClear: () => _passwordController.clear(),
                    ),
                    validator: (v) =>
                        v == null || v.length < 6 ? 'Минимум 6 символов' : null,
                  ),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Text(_error!, style: const TextStyle(color: Colors.red)),
                ],
                const SizedBox(height: 24),
                Appear(
                  index: 4,
                  child: ElevatedButton(
                    onPressed: _isLoading ? null : _submit,
                    child: _isLoading
                        ? const SizedBox(
                            height: 20,
                            width: 20,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Text('Войти'),
                  ),
                ),
                const SizedBox(height: 10),
                Appear(
                  index: 5,
                  child: TextButton(
                    onPressed: () => context.push('/register'),
                    child: const Text('Создать аккаунт'),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
