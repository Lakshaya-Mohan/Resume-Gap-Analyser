import 'package:flutter_test/flutter_test.dart';
import 'package:mobile_application_dev/main.dart';

void main() {
  testWidgets('App smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(const ResumeMatcherApp());
    expect(find.byType(ResumeMatcherApp), findsOneWidget);
  });
}
