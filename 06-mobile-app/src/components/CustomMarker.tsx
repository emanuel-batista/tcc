import React from 'react';
import { StyleSheet, View, Text } from 'react-native';
import { Marker } from 'react-native-maps';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';
import { OtpStop } from '../types/otp.types';

interface CustomMarkerProps {
  stop: OtpStop;
  onPress: (stop: OtpStop) => void;
  isSelected?: boolean;
}

export const CustomMarker: React.FC<CustomMarkerProps> = React.memo(
  ({ stop, onPress, isSelected }) => {
    return (
      <Marker
        coordinate={{
          latitude: stop.lat,
          longitude: stop.lon,
        }}
        onPress={() => onPress(stop)}
        tracksViewChanges={false}
        accessible={true}
        accessibilityRole="button"
        accessibilityLabel={`Ponto de ônibus: ${stop.name}`}
        accessibilityHint="Toque duas vezes para ver detalhes deste ponto ou traçar rota"
      >
        <View style={[styles.markerContainer, isSelected && styles.markerSelected]}>
          <MaterialIcons
            name="directions-bus"
            size={18}
            color={isSelected ? '#ffffff' : '#3c4043'}
          />
        </View>
      </Marker>
    );
  }
);

const styles = StyleSheet.create({
  markerContainer: {
    backgroundColor: '#ffffff',
    padding: 5,
    borderRadius: 14,
    borderWidth: 1.5,
    borderColor: '#5f6368',
    elevation: 3,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.25,
    shadowRadius: 2,
    alignItems: 'center',
    justifyContent: 'center',
  },
  markerSelected: {
    backgroundColor: '#1a73e8',
    borderColor: '#1557b0',
    transform: [{ scale: 1.2 }],
  },
});

