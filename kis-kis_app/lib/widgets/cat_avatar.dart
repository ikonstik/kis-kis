import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:rive/rive.dart' hide LinearGradient;

// Rive 0.14 keeps state-machine inputs for runtime compatibility, but marks
// them deprecated in favor of Data Binding. Our current .riv file uses inputs.
// ignore_for_file: deprecated_member_use

enum AvatarState { idle, thinking, talking, happy }

class CatAvatar extends ConsumerStatefulWidget {
  const CatAvatar({
    super.key,
    this.state = AvatarState.idle,
    this.avatarType = 'cat',
    this.size = 180,
    this.opacity = 1,
    this.fit = BoxFit.contain,
    this.expand = false,
    this.enableManualGestures = false,
    this.onReady,
  });

  static const riveEnabled = bool.fromEnvironment('ENABLE_RIVE_AVATAR');

  static Future<void> preload() async {
    if (!riveEnabled) return;
    try {
      await RiveFile.asset('assets/rive/cat_avatar.riv');
    } catch (_) {
      // Если Rive не загрузился, виджет сам покажет fallback/пустое состояние.
    }
  }

  final AvatarState state;
  final String avatarType;
  final double size;
  final double opacity;
  final BoxFit fit;
  final bool expand;
  final bool enableManualGestures;
  final VoidCallback? onReady;

  @override
  ConsumerState<CatAvatar> createState() => _CatAvatarState();
}

class _CatAvatarState extends ConsumerState<CatAvatar> {
  Artboard? _riveArtboard;
  SimpleAnimation? _idleAnimation;
  SimpleAnimation? _typingAnimation;
  SimpleAnimation? _purrAnimation;
  OneShotAnimation? _meowAnimation;
  bool _riveAvailable = false;
  bool _manualPurring = false;

  @override
  void initState() {
    super.initState();
    if (!CatAvatar.riveEnabled) {
      WidgetsBinding.instance.addPostFrameCallback((_) => widget.onReady?.call());
      return;
    }

    _loadRive();
  }

  @override
  void didUpdateWidget(covariant CatAvatar oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.state != widget.state) {
      _applyState(widget.state);
    }
  }

  @override
  void dispose() {
    super.dispose();
  }

  Future<void> _loadRive() async {
    try {
      final file = await RiveFile.asset('assets/rive/cat_avatar.riv');
      final artboard = file.mainArtboard;

      if (widget.enableManualGestures) {
        _configureInteractiveArtboard(artboard);
      } else {
        _configureChatArtboard(artboard);
      }

      if (mounted) {
        setState(() {
          _riveArtboard = artboard;
          _riveAvailable = true;
        });
        _applyState(widget.state);
        widget.onReady?.call();
      }
    } catch (_) {
      if (mounted) {
        setState(() => _riveAvailable = false);
        widget.onReady?.call();
      }
    }
  }

  void _configureInteractiveArtboard(Artboard artboard) {
    _idleAnimation = SimpleAnimation('Idle');
    artboard.addController(_idleAnimation!);

    for (final name in ['Purr9', 'Cat Purring clip']) {
      final purrAnimation = SimpleAnimation(name, autoplay: false);
      if (artboard.addController(purrAnimation)) {
        _purrAnimation = purrAnimation;
        break;
      }
    }

    _meowAnimation = OneShotAnimation('Meow', autoplay: false);
    artboard.addController(_meowAnimation!);
  }

  void _configureChatArtboard(Artboard artboard) {
    _idleAnimation = SimpleAnimation('Idle');
    artboard.addController(_idleAnimation!);

    final typingAnimation = SimpleAnimation(
      'Cat Purring clip',
      autoplay: false,
    );
    if (artboard.addController(typingAnimation)) {
      _typingAnimation = typingAnimation;
    }

    _meowAnimation = OneShotAnimation('Meow', autoplay: false);
    artboard.addController(_meowAnimation!);
  }

  void _fireMeow() {
    final animation = _meowAnimation;
    if (animation == null) return;
    animation
      ..reset()
      ..isActive = true;
  }

  void _setTypingAnimation(bool isTyping) {
    final animation = _typingAnimation;
    if (animation == null) return;
    animation.isActive = isTyping;
    if (isTyping) {
      _idleAnimation?.isActive = false;
    } else if (!_manualPurring) {
      _idleAnimation?.isActive = true;
    }
  }

  void _startPurr() {
    final purr = _purrAnimation;
    if (purr == null) return;

    _manualPurring = true;
    _idleAnimation?.isActive = false;
    purr.isActive = true;
  }

  void _stopPurr() {
    if (!_manualPurring) return;

    _manualPurring = false;
    _purrAnimation?.isActive = false;
    if (widget.state != AvatarState.talking) {
      _idleAnimation?.isActive = true;
    }
  }

  void _applyState(AvatarState state) {
    // Обходим state machine: в текущем .riv она падает в runtime.
    switch (state) {
      case AvatarState.thinking:
        _setTypingAnimation(false);
        break;
      case AvatarState.talking:
        _setTypingAnimation(true);
        break;
      case AvatarState.happy:
        _setTypingAnimation(false);
        _fireMeow();
        break;
      case AvatarState.idle:
        _setTypingAnimation(false);
        if (!_manualPurring) {
          _idleAnimation?.isActive = true;
        }
        break;
    }
  }

  @override
  Widget build(BuildContext context) {
    if (CatAvatar.riveEnabled && (!_riveAvailable || _riveArtboard == null)) {
      return _wrapAvatar(const SizedBox.shrink());
    }

    if (!CatAvatar.riveEnabled) {
      return _wrapAvatar(
        _FallbackAvatar(
          state: widget.state,
          avatarType: widget.avatarType,
          fit: widget.fit,
        ),
      );
    }

    Widget avatar = Rive(
      artboard: _riveArtboard!,
      fit: widget.fit,
      enablePointerEvents: false,
    );

    if (widget.enableManualGestures) {
      avatar = GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: _fireMeow,
        onLongPressStart: (_) => _startPurr(),
        onLongPressEnd: (_) => _stopPurr(),
        onLongPressCancel: _stopPurr,
        child: avatar,
      );
    }

    return _wrapAvatar(avatar);
  }

  Widget _wrapAvatar(Widget avatar) {
    final content = Opacity(
      opacity: widget.opacity.clamp(0, 1),
      child: avatar,
    );

    if (widget.expand) {
      return SizedBox.expand(child: content);
    }

    return SizedBox(
      width: widget.size,
      height: widget.size,
      child: content,
    );
  }
}

class _FallbackAvatar extends StatefulWidget {
  const _FallbackAvatar({
    required this.state,
    required this.avatarType,
    this.fit = BoxFit.contain,
  });

  final AvatarState state;
  final String avatarType;
  final BoxFit fit;

  @override
  State<_FallbackAvatar> createState() => _FallbackAvatarState();
}

class _FallbackAvatarState extends State<_FallbackAvatar>
    with SingleTickerProviderStateMixin {
  late final AnimationController _bounce;

  @override
  void initState() {
    super.initState();
    _bounce = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    )..repeat(reverse: true);
  }

  @override
  void dispose() {
    _bounce.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final emoji = _emojiForType(widget.avatarType);
    final scale = widget.state == AvatarState.thinking ? 0.95 : 1.0;

    return AnimatedBuilder(
      animation: _bounce,
      builder: (context, child) {
        final offset = widget.state == AvatarState.talking
            ? _bounce.value * 6
            : _bounce.value * 3;
        return Transform.translate(
          offset: Offset(0, -offset),
          child: Transform.scale(
            scale: scale,
            child: child,
          ),
        );
      },
      child: LayoutBuilder(
        builder: (context, constraints) {
          final emojiSize = (constraints.biggest.shortestSide * 0.4)
              .clamp(48.0, 120.0);
          return Container(
            alignment: Alignment.center,
            decoration: widget.fit == BoxFit.cover
                ? BoxDecoration(
                    gradient: LinearGradient(
                      colors: [
                        Theme.of(context)
                            .colorScheme
                            .primary
                            .withValues(alpha: 0.2),
                        Theme.of(context)
                            .colorScheme
                            .secondary
                            .withValues(alpha: 0.25),
                      ],
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                    ),
                  )
                : null,
            child: Container(
              width: emojiSize * 1.4,
              height: emojiSize * 1.4,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                gradient: LinearGradient(
                  colors: [
                    Theme.of(context)
                        .colorScheme
                        .primary
                        .withValues(alpha: 0.2),
                    Theme.of(context)
                        .colorScheme
                        .secondary
                        .withValues(alpha: 0.25),
                  ],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
              ),
              alignment: Alignment.center,
              child: Text(
                emoji,
                style: TextStyle(fontSize: emojiSize),
              ),
            ),
          );
        },
      ),
    );
  }

  String _emojiForType(String type) {
    return switch (type) {
      'fox' => '🦊',
      'bear' => '🐻',
      'owl' => '🦉',
      'dog' => '🐶',
      _ => '🐱',
    };
  }
}
