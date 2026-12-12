import React from 'react';
import {
  StyleSheet,
  View,
  Text,
  FlatList,
  TouchableOpacity,
  Platform,
} from 'react-native';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';
import { OtpRoute, OtpStop } from '../types/otp.types';

interface SearchResultsModalProps {
  visible: boolean;
  routes: OtpRoute[];
  stops: OtpStop[];
  onSelectRoute: (route: OtpRoute) => void;
  onSelectStop: (stop: OtpStop) => void;
  onClose: () => void;
}

export const SearchResultsModal: React.FC<SearchResultsModalProps> = ({
  visible,
  routes,
  stops,
  onSelectRoute,
  onSelectStop,
  onClose,
}) => {
  if (!visible) return null;

  return (
    <View style={styles.overlay}>
      <View style={styles.container}>
        <View style={styles.header}>
          <Text
            style={styles.headerTitle}
            accessible={true}
            accessibilityRole="header"
          >
            Resultados da busca
          </Text>
          <TouchableOpacity
            onPress={onClose}
            style={styles.closeButton}
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Fechar busca"
          >
            <MaterialIcons name="close" size={24} color="#5f6368" />
          </TouchableOpacity>
        </View>

        <FlatList
          data={[
            ...routes.map((r) => ({ type: 'route' as const, item: r })),
            ...stops.map((s) => ({ type: 'stop' as const, item: s })),
          ]}
          keyExtractor={(item, index) =>
            `${item.type}-${item.item.id || index}`
          }
          keyboardShouldPersistTaps="handled"
          contentContainerStyle={styles.listContent}
          renderItem={({ item }) => {
            if (item.type === 'route') {
              const r = item.item as OtpRoute;
              const routeColor = r.color ? `#${r.color}` : '#1a73e8';
              return (
                <TouchableOpacity
                  style={styles.itemRow}
                  onPress={() => onSelectRoute(r)}
                  accessible={true}
                  accessibilityRole="button"
                  accessibilityLabel={`Linha ${r.shortName}: ${r.longName}`}
                  accessibilityHint="Toque duas vezes para exibir o trajeto desta linha no mapa"
                >
                  <View
                    style={[
                      styles.routeBadge,
                      { backgroundColor: routeColor },
                    ]}
                  >
                    <Text style={styles.routeBadgeText}>
                      {r.shortName || 'BUS'}
                    </Text>
                  </View>
                  <View style={styles.itemInfo}>
                    <Text style={styles.itemTitle} numberOfLines={1}>
                      {r.longName || r.shortName}
                    </Text>
                    <Text style={styles.itemSubtitle}>
                      {r.agencyName || 'Transporte Coletivo'}
                    </Text>
                  </View>
                  <MaterialIcons
                    name="chevron-right"
                    size={22}
                    color="#9aa0a6"
                  />
                </TouchableOpacity>
              );
            } else {
              const s = item.item as OtpStop;
              return (
                <TouchableOpacity
                  style={styles.itemRow}
                  onPress={() => onSelectStop(s)}
                  accessible={true}
                  accessibilityRole="button"
                  accessibilityLabel={`Ponto de ônibus: ${s.name}`}
                  accessibilityHint="Toque duas vezes para centralizar no mapa"
                >
                  <View style={styles.stopIconCircle}>
                    <MaterialIcons
                      name="directions-bus"
                      size={20}
                      color="#5f6368"
                    />
                  </View>
                  <View style={styles.itemInfo}>
                    <Text style={styles.itemTitle} numberOfLines={2}>
                      {s.name}
                    </Text>
                    <Text style={styles.itemSubtitle}>
                      {s.code ? `Ponto #${s.code} • Araraquara` : 'Ponto de parada'}
                    </Text>
                  </View>
                  <MaterialIcons
                    name="chevron-right"
                    size={22}
                    color="#9aa0a6"
                  />
                </TouchableOpacity>
              );
            }
          }}
          ListEmptyComponent={
            <View style={styles.emptyContainer}>
              <MaterialIcons name="search-off" size={40} color="#9aa0a6" />
              <Text style={styles.emptyText}>
                Nenhuma linha ou parada encontrada
              </Text>
            </View>
          }
        />
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  overlay: {
    position: 'absolute',
    top: Platform.OS === 'ios' ? 110 : 100,
    left: 16,
    right: 16,
    bottom: 90,
    zIndex: 15,
  },
  container: {
    flex: 1,
    backgroundColor: '#ffffff',
    borderRadius: 16,
    overflow: 'hidden',
    elevation: 8,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 8,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#f1f3f4',
  },
  headerTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#202124',
  },
  closeButton: {
    padding: 4,
  },
  listContent: {
    paddingVertical: 8,
  },
  itemRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#e8eaed',
  },
  routeBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
    marginRight: 12,
    minWidth: 44,
    alignItems: 'center',
    justifyContent: 'center',
  },
  routeBadgeText: {
    color: '#ffffff',
    fontWeight: '700',
    fontSize: 13,
  },
  stopIconCircle: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: '#f1f3f4',
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 12,
  },
  itemInfo: {
    flex: 1,
  },
  itemTitle: {
    fontSize: 15,
    fontWeight: '500',
    color: '#202124',
  },
  itemSubtitle: {
    fontSize: 12,
    color: '#5f6368',
    marginTop: 2,
  },
  emptyContainer: {
    padding: 32,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emptyText: {
    marginTop: 12,
    color: '#5f6368',
    fontSize: 14,
  },
});

