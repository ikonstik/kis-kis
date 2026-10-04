import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../config/api_config.dart';
import '../theme/app_colors.dart';
import '../widgets/appear.dart';
import '../widgets/cat_avatar.dart';

class WelcomeScreen extends StatefulWidget {
  const WelcomeScreen({super.key});

  @override
  State<WelcomeScreen> createState() => _WelcomeScreenState();
}

class _WelcomeScreenState extends State<WelcomeScreen> {
  AvatarState _avatarState = AvatarState.idle;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              if (ApiConfig.showDebugBanner) ...[
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 8,
                  ),
                  decoration: BoxDecoration(
                    color: AppColors.sand,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: AppColors.outline),
                  ),
                  child: Text(
                    'API: ${ApiConfig.baseUrl}',
                    style: const TextStyle(
                      fontSize: 11,
                      color: AppColors.cocoaMuted,
                    ),
                    textAlign: TextAlign.center,
                  ),
                ),
                const SizedBox(height: 16),
              ],
              const Spacer(),
              Appear(
                child: Container(
                  width: 196,
                  height: 196,
                  decoration: const BoxDecoration(
                    shape: BoxShape.circle,
                    color: Color(0xFFFFF7EC),
                    border: Border.fromBorderSide(
                      BorderSide(color: AppColors.outline),
                    ),
                  ),
                  alignment: Alignment.center,
                  child: CatAvatar(
                    state: _avatarState,
                    size: 168,
                    enableManualGestures: true,
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Appear(
                index: 1,
                child: Text(
                  'Kis-Kis',
                  style: theme.textTheme.headlineLarge?.copyWith(
                    fontWeight: FontWeight.w800,
                    color: AppColors.cocoa,
                  ),
                ),
              ),
              const SizedBox(height: 8),
              Appear(
                index: 2,
                child: Text(
                  'Тёплый помощник для учёбы и разговоров',
                  textAlign: TextAlign.center,
                  style: theme.textTheme.bodyLarge?.copyWith(
                    color: AppColors.cocoaMuted,
                    height: 1.4,
                  ),
                ),
              ),
              const Spacer(),
              Appear(
                index: 3,
                child: SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: () {
                      setState(() => _avatarState = AvatarState.happy);
                      context.push('/login');
                    },
                    child: const Text('Я родитель'),
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Appear(
                index: 4,
                child: SizedBox(
                  width: double.infinity,
                  child: OutlinedButton(
                    onPressed: () {
                      setState(() => _avatarState = AvatarState.happy);
                      context.push('/child/login');
                    },
                    child: const Text('Я ребёнок'),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
