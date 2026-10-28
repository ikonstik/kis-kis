import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../legal/consent_texts.dart';
import '../../models/api_exception.dart';
import '../../models/user.dart';
import '../../providers/app_providers.dart';
import '../../services/auth_service.dart';
import '../../theme/app_colors.dart';
import '../../widgets/auth_field_decoration.dart';
import '../../widgets/consent_checkbox.dart';

class PrivacyScreen extends ConsumerStatefulWidget {
  const PrivacyScreen({super.key});

  @override
  ConsumerState<PrivacyScreen> createState() => _PrivacyScreenState();
}

class _PrivacyScreenState extends ConsumerState<PrivacyScreen> {
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final _currentPasswordController = TextEditingController();
  bool _savingProfile = false;
  bool _updatingRestriction = false;
  bool _deleting = false;
  String? _error;

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    _currentPasswordController.dispose();
    super.dispose();
  }

  String _consentStatus(AppUser user, ConsentDoc consent) {
    final fact = user.consentByType(consent.type);
    if (fact != null) {
      final date = formatConsentDate(fact.decidedAt);
      if (fact.granted) {
        return 'Дано $date, версия текста ${fact.textVersion ?? ConsentTexts.version}';
      }
      return 'Отказ зафиксирован $date, версия текста ${fact.textVersion ?? ConsentTexts.version}';
    }
    if (consent.type == ConsentTexts.parent.type && user.parentConsentAt != null) {
      return 'Дано ${formatConsentDate(user.parentConsentAt)}';
    }
    if (consent.type == ConsentTexts.legalRep.type) {
      return user.legalRepConsent
          ? 'Дано ${formatConsentDate(user.legalRepConsentAt)}'
          : 'Не дано';
    }
    if (consent.type == ConsentTexts.journal.type) {
      return user.journalConsent
          ? 'Дано ${formatConsentDate(user.journalConsentAt)}'
          : 'Не дано';
    }
    return 'Нет записи';
  }

  Future<void> _saveProfile() async {
    final email = _emailController.text.trim();
    final password = _passwordController.text;
    final currentPassword = _currentPasswordController.text;
    if (email.isEmpty && password.isEmpty) return;
    if (password.isNotEmpty && currentPassword.isEmpty) {
      setState(() => _error = 'Чтобы сменить пароль, введите текущий');
      return;
    }

    setState(() {
      _savingProfile = true;
      _error = null;
    });
    try {
      await ref
          .read(authServiceProvider)
          .updateProfile(
            email: email.isEmpty ? null : email,
            password: password.isEmpty ? null : password,
            currentPassword: currentPassword.isEmpty ? null : currentPassword,
          );
      ref.invalidate(appUserProvider);
      _passwordController.clear();
      _currentPasswordController.clear();
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(const SnackBar(content: Text('Данные обновлены')));
      }
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _savingProfile = false);
    }
  }

  Future<void> _toggleRestriction(bool restricted) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(restricted ? 'Ограничить обработку?' : 'Снять ограничение?'),
        content: Text(
          restricted
              ? 'Кабинет останется открытым. Запросы в GigaChat не отправятся, '
                    'детские токены будут отозваны.'
              : 'Обработка данных и образовательная услуга снова будут доступны.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Отмена'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Продолжить'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    setState(() {
      _updatingRestriction = true;
      _error = null;
    });
    try {
      await ref
          .read(authServiceProvider)
          .setProcessingRestricted(restricted: restricted);
      ref.invalidate(appUserProvider);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _updatingRestriction = false);
    }
  }

  Future<void> _deleteAccount() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Удалить аккаунт?'),
        content: const Text(
          'Это отзовёт согласие на обработку ваших данных. '
          'Учётная запись и все данные детей будут удалены.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Отмена'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Удалить', style: TextStyle(color: Colors.red)),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    setState(() {
      _deleting = true;
      _error = null;
    });
    try {
      await ref.read(authServiceProvider).deleteAccount();
      if (mounted) context.go('/');
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _deleting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final userAsync = ref.watch(appUserProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Конфиденциальность и данные')),
      body: userAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('Ошибка: $e')),
        data: (user) {
          if (user == null) {
            return const Center(child: Text('Нужно войти в кабинет'));
          }
          if (_emailController.text.isEmpty) {
            _emailController.text = user.email;
          }
          return ListView(
            padding: const EdgeInsets.all(24),
            children: [
              Text(
                'Данные аккаунта',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 8),
              Text('Почта: ${user.email}'),
              const SizedBox(height: 20),
              Text(
                'Изменение данных учетной записи',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _emailController,
                keyboardType: TextInputType.emailAddress,
                decoration: authFieldDecoration(
                  labelText: 'Email',
                  prefixIcon: Icons.email,
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _currentPasswordController,
                obscureText: true,
                decoration: authFieldDecoration(
                  labelText: 'Текущий пароль',
                  prefixIcon: Icons.lock_outline,
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _passwordController,
                obscureText: true,
                decoration: authFieldDecoration(
                  labelText: 'Новый пароль',
                  prefixIcon: Icons.lock,
                ),
              ),
              const SizedBox(height: 12),
              ElevatedButton(
                onPressed: _savingProfile ? null : _saveProfile,
                child: Text(_savingProfile ? 'Сохранение...' : 'Сохранить'),
              ),
              const SizedBox(height: 24),
              Text(
                'Блокирование',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 8),
              Text(
                user.processingRestricted
                    ? 'Обработка ограничена: кабинет открыт, услуга и GigaChat остановлены.'
                    : 'Данные обрабатываются для работы сервиса.',
                style: const TextStyle(color: AppColors.cocoaMuted, height: 1.4),
              ),
              const SizedBox(height: 12),
              OutlinedButton(
                onPressed: _updatingRestriction
                    ? null
                    : () => _toggleRestriction(!user.processingRestricted),
                child: Text(
                  user.processingRestricted
                      ? 'Снять ограничение'
                      : 'Ограничить обработку',
                ),
              ),
              const SizedBox(height: 24),
              Text(
                'Согласия на обработку персональных данных',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 8),
              ...ConsentTexts.all.map(
                (consent) => Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      ConsentLink(consent: consent),
                      Text(
                        _consentStatus(user, consent),
                        style: const TextStyle(
                          color: AppColors.cocoaMuted,
                          height: 1.4,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Text(
                'Отзыв согласия',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 12),
              TextButton(
                onPressed: _deleting ? null : _deleteAccount,
                child: Text(
                  _deleting ? 'Удаление...' : 'Отозвать согласие и удалить аккаунт',
                  style: const TextStyle(color: Colors.red),
                ),
              ),
              if (_error != null) ...[
                const SizedBox(height: 12),
                Text(_error!, style: const TextStyle(color: Colors.red)),
              ],
            ],
          );
        },
      ),
    );
  }
}
