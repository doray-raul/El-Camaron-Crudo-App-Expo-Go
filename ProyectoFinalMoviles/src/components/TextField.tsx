/**
 * FILE: src/components/TextField.tsx  |  Text input with label, help text and red error message.
 * Password fields (secureTextEntry) get an eye button to show or hide what was typed.
 */
import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, TextInputProps, View } from 'react-native';

import { colors, spacing, radius } from '@/theme';

interface Props extends TextInputProps {
  label: string;
  help?: string;
  error?: string;
}

/** TextInput with a label on top, optional help text and the field error message below. */
export function TextField({ label, help, error, style, secureTextEntry, ...props }: Props) {
  const isPassword = !!secureTextEntry;
  // Password fields start hidden; the eye button shows or hides the text
  const [hidden, setHidden] = useState(true);

  // In password fields the keyboard must not capitalize or "correct" the text while it is visible,
  // otherwise the user could send a different password without noticing
  const input = (
    <TextInput
      placeholderTextColor="#A3A7AD"
      style={[
        styles.input,
        props.multiline && styles.multiline,
        isPassword && styles.inputWithEye,
        error ? styles.inputError : null,
        style,
      ]}
      secureTextEntry={isPassword ? hidden : undefined}
      autoCapitalize={isPassword ? 'none' : undefined}
      autoCorrect={isPassword ? false : undefined}
      {...props}
    />
  );

  return (
    <View style={styles.container}>
      <Text style={styles.label}>{label}</Text>
      {isPassword ? (
        <View style={styles.passwordRow}>
          {input}
          <Pressable
            onPress={() => setHidden((value) => !value)}
            hitSlop={8}
            accessibilityRole="button"
            accessibilityLabel={hidden ? 'Mostrar contraseña' : 'Ocultar contraseña'}
            style={styles.eyeButton}
          >
            <Ionicons name={hidden ? 'eye-outline' : 'eye-off-outline'} size={22} color={colors.textMuted} />
          </Pressable>
        </View>
      ) : (
        input
      )}
      {error ? <Text style={styles.error}>{error}</Text> : help ? <Text style={styles.help}>{help}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 6,
  },
  label: {
    fontSize: 14,
    fontWeight: '700',
    color: colors.text,
  },
  input: {
    minHeight: 48,
    borderWidth: 1.5,
    borderColor: colors.border,
    borderRadius: radius.m,
    paddingHorizontal: spacing.m,
    backgroundColor: colors.white,
    fontSize: 15,
    color: colors.text,
  },
  multiline: {
    minHeight: 96,
    paddingTop: spacing.m,
    textAlignVertical: 'top',
  },
  // Room on the right so the text never goes under the eye button
  inputWithEye: {
    paddingRight: 48,
  },
  inputError: {
    borderColor: colors.error,
  },
  // The eye button sits inside the input, on its right side
  passwordRow: {
    justifyContent: 'center',
  },
  eyeButton: {
    position: 'absolute',
    right: 0,
    top: 0,
    bottom: 0,
    width: 48,
    alignItems: 'center',
    justifyContent: 'center',
  },
  help: {
    fontSize: 12,
    color: colors.textMuted,
  },
  error: {
    fontSize: 12,
    fontWeight: '600',
    color: colors.error,
  },
});
