import React from 'react';
import {
  StyleSheet,
  View,
  Text,
  TouchableOpacity,
  Platform,
} from 'react-native';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';
import { OtpStop } from '../types/otp.types';

interface StopDetailCardProps {
  stop: OtpStop;
  onSetOrigin: (stop: OtpStop) => void;
  onSetDestination: (stop: OtpStop) => void;
  onClose: () => void;
}

export const StopDetailCard: React.FC<StopDetailCardProps> = ({
  stop,
  onSetOrigin,
  onSetDestination,
  onClose,
}) => {
  return (
    <View style={styles.container} pointerEvents="box-none">
      <View
        style={styles.card}
        accessible={true}
        accessibilityRole="summary"
        accessibilityLabel={`Ponto de parada selecionado: ${stop.name}.`}
      >
        <View style={styles.header}>
          <View style={styles.iconCircle}>
            <MaterialIcons name="directions-bus" size={22} color="#1a73e8" />
          </View>
          <View style={styles.titleArea}>
            <Text style={styles.title} numberOfLines={2}>
              {stop.name}
            </Text>
            <Text style={styles.subtitle}>
              {stop.code ? `Ponto #${stop.code} • Araraquara` : 'Parada de Ônibus • Araraquara'}
            </Text>
          </View>
          <TouchableOpacity
            style={styles.closeBtn}
            onPress={onClose}
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Fechar detalhes do ponto"
          >
            <MaterialIcons name="close" size={22} color="#5f6368" />
          </TouchableOpacity>
        </View>

        <View style={styles.actionsRow}>
          <TouchableOpacity
            style={[styles.actionBtn, styles.originBtn]}
            onPress={() => onSetOrigin(stop)}
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Definir este ponto como origem da viagem"
            accessibilityHint="Toque duas vezes para definir a partida da rota aqui"
          >
            <MaterialIcons name="my-location" size={18} color="#1a73e8" />
            <Text style={styles.originBtnText}>Partir daqui</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[styles.actionBtn, styles.destBtn]}
            onPress={() => onSetDestination(stop)}
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Definir este ponto como destino da viagem"
            accessibilityHint="Toque duas vezes para traçar rota até este ponto"
          >
            <MaterialIcons name="directions" size={18} color="#ffffff" />
            <Text style={styles.destBtnText}>Ir para cá</Text>
          </TouchableOpacity>
        </View>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    position: 'absolute',
    bottom: Platform.OS === 'ios' ? 96 : 84,
    left: 16,
    right: 16,
    zIndex: 12,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: 16,
    padding: 16,
    elevation: 6,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.2,
    shadowRadius: 5,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
  },
  iconCircle: {
    width: 38,
    height: 38,
    borderRadius: 19,
    backgroundColor: '#e8f0fe',
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 12,
    marginTop: 2,
  },
  titleArea: {
    flex: 1,
  },
  title: {
    fontSize: 15,
    fontWeight: '600',
    color: '#202124',
    lineHeight: 20,
  },
  subtitle: {
    fontSize: 12,
    color: '#5f6368',
    marginTop: 3,
  },
  closeBtn: {
    padding: 4,
    marginLeft: 6,
  },
  actionsRow: {
    flexDirection: 'row',
    marginTop: 14,
    gap: 10,
  },
  actionBtn: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 10,
    borderRadius: 24,
  },
  originBtn: {
    backgroundColor: '#f1f3f4',
  },
  originBtnText: {
    fontSize: 13,
    fontWeight: '600',
    color: '#1a73e8',
    marginLeft: 6,
  },
  destBtn: {
    backgroundColor: '#1a73e8',
  },
  destBtnText: {
    fontSize: 13,
    fontWeight: '600',
    color: '#ffffff',
    marginLeft: 6,
  },
});

