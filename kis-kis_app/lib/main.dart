import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app.dart';
import 'widgets/cat_avatar.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await CatAvatar.preload();
  runApp(const ProviderScope(child: KisKisApp()));
}
