package vn.vhbchieu.sharedspawn;

import java.io.IOException;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import org.bukkit.configuration.InvalidConfigurationException;
import org.bukkit.configuration.file.YamlConfiguration;

/** One atomic file for the manager allowlist, destination and enabled flag. */
public final class StateStore {
    public record Point(UUID worldId, String worldName, double x, double y, double z,
                        float yaw, float pitch) {
        public Point {
            Objects.requireNonNull(worldId);
            Objects.requireNonNull(worldName);
            if (!Double.isFinite(x) || !Double.isFinite(y) || !Double.isFinite(z)
                    || !Float.isFinite(yaw) || !Float.isFinite(pitch)
                    || Math.abs(x) > 30_000_000 || Math.abs(z) > 30_000_000
                    || y < -2048 || y > 2048 || Math.abs(pitch) > 90) {
                throw new IllegalArgumentException("Invalid spawn coordinates");
            }
        }
    }

    public record State(Set<UUID> managers, boolean enabled, Point point) {
        public State {
            managers = Set.copyOf(managers);
            if (enabled && point == null) throw new IllegalArgumentException("Enabled without a point");
        }
    }

    private final Path file;

    public StateStore(Path file) { this.file = file; }

    public State load() throws IOException, InvalidConfigurationException {
        var yaml = new YamlConfiguration();
        yaml.load(file.toFile()); // Deliberately reject malformed files rather than silently resetting.
        if (!yaml.isList("allowed-managers") || !yaml.isBoolean("enabled")) {
            throw new IllegalArgumentException("Missing manager list or enabled boolean");
        }
        Set<UUID> managers = new HashSet<>();
        for (Object value : yaml.getList("allowed-managers")) {
            if (!(value instanceof String text)) throw new IllegalArgumentException("Manager must be UUID");
            managers.add(UUID.fromString(text));
        }
        Point point = null;
        if (yaml.contains("spawn")) {
            if (!yaml.isConfigurationSection("spawn")) throw new IllegalArgumentException("Invalid spawn");
            for (String key : List.of("world-id", "world-name")) {
                if (!yaml.isString("spawn." + key)) throw new IllegalArgumentException("Missing " + key);
            }
            for (String key : List.of("x", "y", "z", "yaw", "pitch")) {
                if (!(yaml.get("spawn." + key) instanceof Number)) {
                    throw new IllegalArgumentException("Missing coordinate " + key);
                }
            }
            point = new Point(UUID.fromString(yaml.getString("spawn.world-id")),
                    yaml.getString("spawn.world-name"), yaml.getDouble("spawn.x"),
                    yaml.getDouble("spawn.y"), yaml.getDouble("spawn.z"),
                    (float) yaml.getDouble("spawn.yaw"), (float) yaml.getDouble("spawn.pitch"));
        }
        return new State(managers, yaml.getBoolean("enabled"), point);
    }

    public void save(State state) throws IOException {
        var yaml = new YamlConfiguration();
        yaml.set("allowed-managers", state.managers().stream().map(UUID::toString).sorted().toList());
        yaml.set("enabled", state.enabled());
        Point p = state.point();
        if (p != null) {
            yaml.set("spawn.world-id", p.worldId().toString());
            yaml.set("spawn.world-name", p.worldName());
            yaml.set("spawn.x", p.x()); yaml.set("spawn.y", p.y()); yaml.set("spawn.z", p.z());
            yaml.set("spawn.yaw", p.yaw()); yaml.set("spawn.pitch", p.pitch());
        }
        Path temporary = Files.createTempFile(file.toAbsolutePath().getParent(), ".sharedspawn-", ".tmp");
        try {
            Files.writeString(temporary, yaml.saveToString(), StandardCharsets.UTF_8);
            try (var channel = FileChannel.open(temporary, StandardOpenOption.WRITE)) { channel.force(true); }
            Files.move(temporary, file, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(temporary);
        }
    }
}
