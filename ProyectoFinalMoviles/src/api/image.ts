/**
 * FILE: src/api/image.ts  |  How a picked image is attached to a FormData before uploading it.
 */
import { File } from 'expo-file-system';
import { Platform } from 'react-native';

/** Image picked with the selector, before uploading it. */
export interface SelectedImage {
  uri: string;
  name: string;
  type: string;
}

/**
 * Appends the image to the FormData (used by dishes and products).
 * - Browser: the picked image is a "blob:" URI, so it is first converted into a real Blob.
 * - Android/iOS: since Expo SDK 56 the global fetch is expo/fetch, which only accepts strings and Blobs
 *   in a FormData. The old React Native { uri, name, type } object makes the request fail before it is
 *   sent ("No se pudo conectar"). A File from expo-file-system is a Blob that points to the image on the
 *   phone, so it is sent as is.
 */
export async function appendImage(form: FormData, image: SelectedImage) {
  if (Platform.OS === 'web') {
    const blob = await (await fetch(image.uri)).blob();
    form.append('image', blob, image.name);
  } else {
    form.append('image', new File(image.uri), image.name);
  }
}
