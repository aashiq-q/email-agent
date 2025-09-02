import React from 'react';
import { View, StyleSheet } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import ChatNavigator from '../components/ChatNavigator';

export default function Index() {
  return (
    <View style={styles.container}>
      <StatusBar style="light" />
      <ChatNavigator />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000000',
  },
});