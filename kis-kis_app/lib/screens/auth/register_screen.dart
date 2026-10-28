import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../legal/consent_texts.dart';
import '../../models/api_exception.dart';
import '../../services/auth_service.dart';
import '../../theme/app_colors.dart';
import '../../widgets/appear.dart';
import '../../widgets/auth_field_decoration.dart';
import '../../widgets/consent_checkbox.dart';

class RegisterScreen extends ConsumerStatefulWidget {
  const RegisterScreen({super.key});

  @override
  ConsumerState<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends ConsumerState<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmController = TextEditingController();
  bool _isLoading = false;
  bool _passwordVisible = false;
  bool _confirmVisible = false;
  bool _parentConsent = false;
  bool _legalRepConsent = false;
  bool _journalConsent = false;
  String? _parentConsentError;
  String? _legalRepConsentError;
  String? _error;

  final _emailFocusNode = FocusNode();
  final _passwordFocusNode = FocusNode();
  final _confirmFocusNode = FocusNode();

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    _confirmController.dispose();
    _emailFocusNode.dispose();
    _passwordFocusNode.dispose();
    _confirmFocusNode.dispose();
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
    if (!_parentConsent || !_legalRepConsent) {
      setState(() {
        _parentConsentError = _parentConsent
            ? null
            : 'Нужно дать это согласие, чтобы создать аккаунт';
        _legalRepConsentError = _legalRepConsent
            ? null
            : 'Нужно дать это согласие, чтобы создать аккаунт';
      });
      return;
    }

    setState(() {
      _isLoading = true;
      _error = null;
      _parentConsentError = null;
      _legalRepConsentError = null;
    });

    try {
      final auth = ref.read(authServiceProvider);
      await auth.register(
        _emailController.text,
        _passwordController.text,
        parentConsent: _parentConsent,
        legalRepConsent: _legalRepConsent,
        journalConsent: _journalConsent,
      );
      await auth.saveRole(roleParent);
      if (mounted) context.go('/parent');
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Регистрация')),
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
                    'Создайте аккаунт',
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
                    'Один профиль родителя — несколько детей и их прогресс.',
                    style: TextStyle(color: AppColors.cocoaMuted, height: 1.4),
                  ),
                ),
                const SizedBox(height: 24),
                TextFormField(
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
                const SizedBox(height: 12),
                TextFormField(
                  focusNode: _passwordFocusNode,
                  onFieldSubmitted: (_) => _fieldFocusChange(
                    context,
                    _passwordFocusNode,
                    _confirmFocusNode,
                  ),
                  controller: _passwordController,
                  obscureText: !_passwordVisible,
                  decoration: authFieldDecoration(
                    labelText: 'Пароль',
                    prefixIcon: Icons.lock,
                    suffixIcon: HoldToRevealSuffix(
                      visible: _passwordVisible,
                      onHoldChanged: (visible) {
                        setState(() => _passwordVisible = visible);
                      },
                    ),
                  ),
                  validator: (v) =>
                      v == null || v.length < 6 ? 'Минимум 6 символов' : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  focusNode: _confirmFocusNode,
                  onFieldSubmitted: (_) => _submit(),
                  controller: _confirmController,
                  obscureText: !_confirmVisible,
                  decoration: authFieldDecoration(
                    labelText: 'Повторите пароль',
                    prefixIcon: Icons.lock,
                    suffixIcon: HoldToRevealSuffix(
                      visible: _confirmVisible,
                      onHoldChanged: (visible) {
                        setState(() => _confirmVisible = visible);
                      },
                    ),
                  ),
                  validator: (v) {
                    if (v != _passwordController.text) {
                      return 'Пароли не совпадают';
                    }
                    return null;
                  },
                ),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Text(_error!, style: const TextStyle(color: Colors.red)),
                ],
                const SizedBox(height: 20),
                ConsentCheckbox(
                  consent: ConsentTexts.parent,
                  value: _parentConsent,
                  onChanged: (value) {
                    setState(() {
                      _parentConsent = value;
                      _parentConsentError = null;
                    });
                  },
                  errorText: _parentConsentError,
                ),
                ConsentCheckbox(
                  consent: ConsentTexts.legalRep,
                  value: _legalRepConsent,
                  onChanged: (value) {
                    setState(() {
                      _legalRepConsent = value;
                      _legalRepConsentError = null;
                    });
                  },
                  errorText: _legalRepConsentError,
                ),
                ConsentCheckbox(
                  consent: ConsentTexts.journal,
                  value: _journalConsent,
                  onChanged: (value) => setState(() => _journalConsent = value),
                ),
                const SizedBox(height: 24),
                ElevatedButton(
                  onPressed: _isLoading ? null : _submit,
                  child: _isLoading
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Text('Зарегистрироваться'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
