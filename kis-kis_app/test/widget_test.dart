import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:kis_kis_app/screens/welcome_screen.dart';

void main() {
  testWidgets('Welcome screen shows role buttons', (WidgetTester tester) async {
    await tester.pumpWidget(
      const MaterialApp(home: WelcomeScreen()),
    );

    expect(find.text('Kis-Kis'), findsOneWidget);
    expect(find.text('Я родитель'), findsOneWidget);
    expect(find.text('Я ребёнок'), findsOneWidget);
  });
}
