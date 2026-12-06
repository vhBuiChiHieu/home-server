package vn.vhbchieu.sharedspawn;

import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.logging.Logger;
import org.bukkit.*;
import org.bukkit.block.Block;
import org.bukkit.command.*;
import org.bukkit.entity.Player;
import org.bukkit.event.player.PlayerRespawnEvent;
import org.bukkit.event.player.PlayerRespawnEvent.RespawnReason;
import org.bukkit.util.BoundingBox;
import vn.vhbchieu.sharedspawn.StateStore.*;

/** Standalone behavioral check against the deployed Paper API. Never loaded as a plugin. */
public final class SharedSpawnCheck {
    private static int checks;
    private static boolean obstructed, floorMissing, generated = true, available = true, borderInside = true;
    private static int personalSpawnWrites;
    private static final UUID MANAGER = UUID.fromString("683251d0-0dd1-498d-a434-02cc557861a2");
    private static final UUID WORLD = UUID.fromString("093386b5-7415-4a35-b56f-3f7597a03a30");
    private static final List<String> messages = new ArrayList<>();

    public static void main(String[] args) throws Exception {
        Path directory = Files.createTempDirectory("sharedspawn-check-");
        try {
            run(directory);
            System.out.println("SHAREDSPAWN_OK " + checks + " behavioral assertions; personal spawn writes=" + personalSpawnWrites);
        } finally {
            try (var paths = Files.walk(directory)) {
                for (Path path : paths.sorted(Comparator.reverseOrder()).toList()) Files.delete(path);
            }
        }
    }

    private static void run(Path directory) throws Exception {
        WorldBorder border = proxy(WorldBorder.class, (p,m,a) -> m.getName().equals("isInside") ? borderInside : basic(p,m,a));
        Block floor = proxy(Block.class, (p,m,a) -> switch (m.getName()) {
            case "getType" -> Material.STONE;
            case "isSolid" -> !floorMissing;
            case "getBoundingBox" -> new BoundingBox(10, 63, -3, 11, 64, -2);
            default -> basic(p,m,a);
        });
        Block air = proxy(Block.class, (p,m,a) -> m.getName().equals("isEmpty") ? !obstructed : basic(p,m,a));
        World world = proxy(World.class, (p,m,a) -> switch (m.getName()) {
            case "getUID" -> WORLD;
            case "getName" -> "world";
            case "getMinHeight" -> -64;
            case "getMaxHeight" -> 320;
            case "getWorldBorder" -> border;
            case "isChunkGenerated" -> generated;
            case "getBlockAt" -> ((Integer) a[1]) == 63 ? floor : air;
            default -> basic(p,m,a);
        });
        Player manager = player(MANAGER, world, false);
        Player outsiderOp = player(UUID.fromString("df9bc467-4211-44c5-a97b-69c6cb46a21d"), world, true);
        ConsoleCommandSender console = proxy(ConsoleCommandSender.class, SharedSpawnCheck::sender);
        BlockCommandSender commandBlock = proxy(BlockCommandSender.class, SharedSpawnCheck::sender);
        var store = new StateStore(directory.resolve("config.yml"));
        var initial = new State(Set.of(MANAGER), false, null);
        store.save(initial);
        check(store.load().equals(initial), "initial file roundtrip");
        var controller = new SharedSpawnController(store, store.load(), id -> available && WORLD.equals(id) ? world : null, Logger.getLogger("SharedSpawnCheck"));
        command(controller, manager, "on");
        check(!store.load().enabled(), "cannot enable without point");
        for (String sub : List.of("set", "on", "off", "status")) {
            command(controller, outsiderOp, sub);
            check(messages.getLast().contains("không nằm"), "OP outsider denied " + sub);
        }
        command(controller, commandBlock, "status");
        check(messages.getLast().contains("không nằm"), "command block denied");
        check(controller.onTabComplete(outsiderOp, null, "sharedspawn", new String[]{""}).isEmpty(), "outsider no completions");
        check(controller.onTabComplete(manager, null, "sharedspawn", new String[]{"o"}).equals(List.of("on", "off")), "manager completions");
        command(controller, console, "set");
        check(store.load().point() == null, "console cannot invent point");
        obstructed = true;
        command(controller, manager, "set");
        check(store.load().point() == null, "obstructed set rejected");
        obstructed = false;
        floorMissing = true;
        command(controller, manager, "set");
        check(store.load().point() == null, "missing floor set rejected");
        floorMissing = false;
        borderInside = false;
        command(controller, manager, "set");
        check(store.load().point() == null, "outside border set rejected");
        borderInside = true;
        generated = false;
        command(controller, manager, "set");
        check(store.load().point() == null, "ungenerated chunk rejected");
        generated = true;
        command(controller, manager, "set");
        Point point = store.load().point();
        check(point != null && point.x() == 10.5 && point.y() == 64 && point.z() == -2.5, "set centers block including negative z");
        check(!store.load().enabled(), "set does not enable");
        command(controller, manager, "on");
        check(store.load().enabled(), "manager can enable");
        Location bed = new Location(world, 100.5, 70, 100.5);
        for (boolean anchor : List.of(false, true)) {
            var event = event(outsiderOp, bed, !anchor, anchor, RespawnReason.DEATH);
            controller.onRespawn(event);
            check(event.getRespawnLocation().getX() == 10.5, "override death " + (anchor ? "anchor" : "bed") + " for non-manager");
        }
        for (RespawnReason reason : List.of(RespawnReason.END_PORTAL, RespawnReason.PLUGIN)) {
            var event = event(manager, bed, false, false, reason);
            controller.onRespawn(event);
            check(event.getRespawnLocation().equals(bed), "keep " + reason);
        }
        available = false;
        checkFallback(controller, manager, bed, "missing world fallback");
        available = true;
        obstructed = true;
        checkFallback(controller, manager, bed, "obstructed fallback");
        obstructed = false;
        floorMissing = true;
        checkFallback(controller, manager, bed, "missing floor fallback");
        floorMissing = false;
        var restarted = new SharedSpawnController(store, store.load(), id -> world, Logger.getLogger("SharedSpawnCheck"));
        var afterRestart = event(manager, bed, true, false, RespawnReason.DEATH);
        restarted.onRespawn(afterRestart);
        check(afterRestart.getRespawnLocation().getX() == 10.5, "restart retains enabled and point");
        command(restarted, console, "off");
        check(!store.load().enabled() && store.load().point().equals(point), "console off retains point");
        checkFallback(restarted, manager, bed, "off restores vanilla bed");
        var offRestart = new SharedSpawnController(store, store.load(), id -> world, Logger.getLogger("SharedSpawnCheck"));
        checkFallback(offRestart, manager, bed, "off persists restart");
        command(offRestart, outsiderOp, "on");
        check(!store.load().enabled(), "OP cannot re-enable");
        Path blocked = directory.resolve("directory-instead-of-config");
        Files.createDirectory(blocked);
        var failedSave = new SharedSpawnController(new StateStore(blocked), new State(Set.of(MANAGER), false, point), id -> world, Logger.getLogger("SharedSpawnCheck"));
        command(failedSave, manager, "on");
        check(messages.getLast().contains("Không lưu"), "save failure surfaced");
        checkFallback(failedSave, manager, bed, "save failure keeps memory off");
        Files.writeString(directory.resolve("bad.yml"), "allowed-managers: [not-a-uuid]\nenabled: false\n");
        checkReject(new StateStore(directory.resolve("bad.yml")), "bad UUID fails closed");
        Files.writeString(directory.resolve("bad.yml"), "allowed-managers: []\nenabled: true\n");
        checkReject(new StateStore(directory.resolve("bad.yml")), "on without point fails closed");
        Files.writeString(directory.resolve("bad.yml"), "allowed-managers: [\nenabled: false\n");
        checkReject(new StateStore(directory.resolve("bad.yml")), "malformed YAML rejected");
        check(personalSpawnWrites == 0, "no personal spawn setters invoked");
    }

    private static void checkReject(StateStore store, String label) throws Exception {
        boolean rejected = false;
        try { store.load(); } catch (IllegalArgumentException | org.bukkit.configuration.InvalidConfigurationException error) { rejected = true; }
        check(rejected, label);
    }
    private static void checkFallback(SharedSpawnController c, Player p, Location bed, String label) {
        var event = event(p, bed, true, false, RespawnReason.DEATH);
        c.onRespawn(event);
        check(event.getRespawnLocation().equals(bed), label);
    }
    private static PlayerRespawnEvent event(Player p, Location at, boolean bed, boolean anchor, RespawnReason reason) {
        return new PlayerRespawnEvent(p, at.clone(), bed, anchor, false, reason);
    }
    private static void command(SharedSpawnController c, CommandSender sender, String sub) {
        c.onCommand(sender, null, "sharedspawn", new String[]{sub});
    }
    private static Player player(UUID uuid, World world, boolean op) {
        return proxy(Player.class, (p,m,a) -> switch (m.getName()) {
            case "getUniqueId" -> uuid;
            case "getLocation" -> new Location(world, 10.9, 64, -2.1, 45, 12);
            case "isOp", "hasPermission" -> op;
            case "setRespawnLocation", "setBedSpawnLocation" -> { personalSpawnWrites++; yield null; }
            default -> sender(p,m,a);
        });
    }
    private static Object sender(Object p, Method m, Object[] a) {
        if (m.getName().equals("sendMessage") && a[0] instanceof String text) { messages.add(text); return null; }
        if (m.getName().equals("getName")) return "check-sender";
        return basic(p,m,a);
    }
    private static Object basic(Object p, Method m, Object[] a) {
        return switch (m.getName()) {
            case "equals" -> p == a[0];
            case "hashCode" -> System.identityHashCode(p);
            case "toString" -> "test-proxy";
            default -> {
                Class<?> type = m.getReturnType();
                if (type == boolean.class) yield false;
                if (type == int.class) yield 0;
                if (type == long.class) yield 0L;
                if (type == double.class) yield 0D;
                if (type == float.class) yield 0F;
                yield null;
            }
        };
    }
    private static <T> T proxy(Class<T> type, InvocationHandler handler) {
        return type.cast(Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[]{type}, handler));
    }
    private static void check(boolean ok, String description) {
        if (!ok) throw new AssertionError(description);
        checks++;
        System.out.println("PASS " + description);
    }
}
