import React from 'react';
import {
  StyleSheet,
  View,
  Text,
  TouchableOpacity,
  Platform,
} from 'react-native';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';
import { OtpRoute } from '../types/otp.types';

interface LineDetailCardProps {
  route: OtpRoute;
  stopsCount: number;
  onClose: () => void;
}

export const LineDetailCard: React.FC<LineDetailCardProps> = ({
  route,
  stopsCount,
  onClose,
}) => {
  const routeColor = route.color ? `#${route.color}` : '#1a73e8';

  return (
    <View style={styles.container} pointerEvents="box-none">
      <View
        style={styles.card}
        accessible={true}
        accessibilityRole="summary"
        accessibilityLabel={`Detalhes da Linha ${route.shortName}: ${route.longName}. ${stopsCount} paradas no trajeto.`}
      >
        <View style={styles.header}>
          <View style={[styles.badge, { backgroundColor: routeColor }]}>
            <Text style={styles.badgeText}>{route.shortName}</Text>
          </View>
          <View style={styles.titleArea}>
            <Text style={styles.title} numberOfLines={1}>
              {route.longName || route.shortName}
            </Text>
            <Text style={styles.subtitle}>
              {route.agencyName || 'Transporte Coletivo'} • {stopsCount} paradas
            </Text>
          </View>
          <TouchableOpacity
            style={styles.closeBtn}
            onPress={onClose}
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Fechar detalhes da linha"
            accessibilityHint="Toque duas vezes para remover o trajeto da linha do mapa"
          >
            <MaterialIcons name="close" size={22} color="#5f6368" />
          </TouchableOpacity>
        </View>

        <View style={styles.footerRow}>
          <View style={styles.indicatorItem}>
            <MaterialIcons name="alt-route" size={18} color="#1a73e8" />
            <Text style={styles.indicatorText}>Trajeto ativo no mapa</Text>
          </View>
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
    padding: 14,
    elevation: 6,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.2,
    shadowRadius: 5,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  badge: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 8,
    marginRight: 12,
  },
  badgeText: {
    color: '#ffffff',
    fontWeight: '700',
    fontSize: 14,
  },
  titleArea: {
    flex: 1,
  },
  title: {
    fontSize: 15,
    fontWeight: '600',
    color: '#202124',
  },
  subtitle: {
    fontSize: 12,
    color: '#5f6368',
    marginTop: 2,
  },
  closeBtn: {
    padding: 6,
  },
  footerRow: {
    marginTop: 10,
    paddingTop: 8,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: '#e8eaed',
    flexDirection: 'row',
    alignItems: 'center',
  },
  indicatorItem: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  indicatorText: {
    fontSize: 12,
    color: '#1a73e8',
    fontWeight: '500',
    marginLeft: 6,
  },
});

