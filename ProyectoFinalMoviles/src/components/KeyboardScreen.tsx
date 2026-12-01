/**
 * FILE: src/components/KeyboardScreen.tsx  |  Screen wrapper that moves the content up when the keyboard opens.
 */
import { ReactNode } from 'react';
import { KeyboardAvoidingView, Platform, StyleProp, StyleSheet, ViewStyle } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

// Height of the navigation header without the status bar (React Navigation defaults)
const HEADER_HEIGHT = Platform.OS === 'ios' ? 44 : 56;

interface Props {
  children: ReactNode;
  /** true when the screen has the navigation header on top (most screens). */
  withHeader?: boolean;
  style?: StyleProp<ViewStyle>;
}

/**
 * Wraps a form screen so the keyboard of the phone never covers the field being typed in.
 * Android apps are "edge-to-edge" (they draw behind the system bars), so the window is not
 * resized when the keyboard opens: this view adds the space instead. In the browser it does nothing.
 */
export function KeyboardScreen({ children, withHeader = true, style }: Props) {
  const insets = useSafeAreaInsets();

  return (
    <KeyboardAvoidingView
      style={[styles.flex, style]}
      behavior={Platform.OS === 'web' ? undefined : 'padding'}
      keyboardVerticalOffset={withHeader ? insets.top + HEADER_HEIGHT : 0}
      enabled={Platform.OS !== 'web'}
    >
      {children}
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
  },
});
