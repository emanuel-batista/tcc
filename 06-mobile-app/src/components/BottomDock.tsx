import React from 'react';
import {
  StyleSheet,
  View,
  TouchableOpacity,
  Platform,
} from 'react-native';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';
import { AppDockMode } from '../types/otp.types';

interface BottomDockProps {
  mode: AppDockMode;
  onSelectMode: (mode: AppDockMode) => void;
}

export const BottomDock: React.FC<BottomDockProps> = ({
  mode,
  onSelectMode,
}) => {
  return (
    <View style={styles.container} pointerEvents="box-none">
      <View
        style={styles.dockPill}
        accessible={true}
        accessibilityRole="tablist"
        accessibilityLabel="Alternador de visualização do mapa"
      >
        <TouchableOpacity
          style={[styles.tabButton, mode === 'map' && styles.tabButtonActive]}
          onPress={() => onSelectMode('map')}
          accessible={true}
          accessibilityRole="tab"
          accessibilityState={{ selected: mode === 'map' }}
          accessibilityLabel="Modo Mapa Geral"
          accessibilityHint="Toque duas vezes para visualizar o mapa normal sem marcadores de parada"
        >
          <MaterialIcons
            name="map"
            size={26}
            color={mode === 'map' ? '#1a73e8' : '#3c4043'}
          />
        </TouchableOpacity>

        <TouchableOpacity
          style={[styles.tabButton, mode === 'stops' && styles.tabButtonActive]}
          onPress={() => onSelectMode('stops')}
          accessible={true}
          accessibilityRole="tab"
          accessibilityState={{ selected: mode === 'stops' }}
          accessibilityLabel="Modo Paradas de Ônibus"
          accessibilityHint="Toque duas vezes para exibir os pontos e paradas de ônibus sobre o mapa"
        >
          <MaterialIcons
            name="directions-bus"
            size={26}
            color={mode === 'stops' ? '#1a73e8' : '#3c4043'}
          />
        </TouchableOpacity>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    position: 'absolute',
    bottom: Platform.OS === 'ios' ? 40 : 28,
    left: 0,
    right: 0,
    alignItems: 'center',
    zIndex: 10,
  },
  dockPill: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#ffffff',
    borderRadius: 30,
    paddingVertical: 6,
    paddingHorizontal: 12,
    elevation: 6,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.2,
    shadowRadius: 5,
  },
  tabButton: {
    paddingVertical: 8,
    paddingHorizontal: 18,
    borderRadius: 20,
    justifyContent: 'center',
    alignItems: 'center',
  },
  tabButtonActive: {
    backgroundColor: '#e8f0fe',
  },
});

