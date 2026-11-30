import * as Notifications from 'expo-notifications';
import { router } from 'expo-router';
import { DarkTheme, DefaultTheme, ThemeProvider } from 'expo-router/react-navigation';
import { Stack } from 'expo-router/stack';
import { useEffect } from 'react';
import { Platform, useColorScheme } from 'react-native';

import { LanguageToggle } from '@/components/language-toggle';
import { LanguageProvider, useLanguage } from '@/i18n';

// Notifications are not available on web (browser demo), so skip them there.
const isWeb = Platform.OS === 'web';

if (!isWeb) {
  Notifications.setNotificationHandler({
    handleNotification: async () => ({
      shouldPlaySound: false,
      shouldSetBadge: false,
      shouldShowBanner: true,
      shouldShowList: true,
    }),
  });
}

// Platform.OS never changes at runtime, so choosing the hook once here is safe.
const useLastResponse = isWeb ? () => null : Notifications.useLastNotificationResponse;

export default function RootLayout() {
  const colorScheme = useColorScheme();
  // The colours in theme.ts are fixed light colours on web, so a dark header over light cards
  // looked broken. Use the light theme on web; phones still follow the system setting.
  const dark = !isWeb && colorScheme === 'dark';
  return (
    <ThemeProvider value={dark ? DarkTheme : DefaultTheme}>
      <LanguageProvider>
        <AppStack />
      </LanguageProvider>
    </ThemeProvider>
  );
}

function AppStack() {
  const { t } = useLanguage();
  const response = useLastResponse();

  // Tapping a deadline reminder opens that notice.
  useEffect(() => {
    const slug = response?.notification.request.content.data?.slug;
    if (typeof slug === 'string') router.push({ pathname: '/[slug]', params: { slug } });
  }, [response]);

  return (
    <Stack screenOptions={{ headerBackButtonDisplayMode: 'minimal', headerRight: () => <LanguageToggle /> }}>
      <Stack.Screen name="index" options={{ title: t.appTitle, headerLargeTitleEnabled: true }} />
      <Stack.Screen name="[slug]" options={{ title: '' }} />
    </Stack>
  );
}
