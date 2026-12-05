import java.io.*;
import java.lang.reflect.Proxy;
import java.util.*;
import java.util.logging.Logger;
import java.util.zip.ZipFile;
import org.bukkit.Bukkit;
import org.bukkit.Server;
import org.bukkit.permissions.*;
import org.bukkit.plugin.*;
import org.yaml.snakeyaml.Yaml;

/** Standalone check using the deployed Paper API. Never loaded as a plugin. */
public class PermissionCheck {
    public static void main(String[] args) throws Exception {
        Class<?> impl = Class.forName("io.papermc.paper.plugin.manager.NormalPaperPermissionManager");
        var constructor = impl.getDeclaredConstructor();
        constructor.setAccessible(true);
        Object implementation = constructor.newInstance();
        PluginManager manager = (PluginManager) Proxy.newProxyInstance(PluginManager.class.getClassLoader(), new Class<?>[]{PluginManager.class}, (proxy, method, values) -> {
            var actual = impl.getMethod(method.getName(), method.getParameterTypes());
            actual.setAccessible(true);
            return actual.invoke(implementation, values);
        });
        Server server = (Server) Proxy.newProxyInstance(Server.class.getClassLoader(), new Class<?>[]{Server.class}, (proxy, method, values) -> switch(method.getName()) {
            case "getPluginManager" -> manager;
            case "getLogger" -> Logger.getLogger("QoLCheck");
            case "getName", "getVersion", "getBukkitVersion" -> "standalone-qol-check";
            default -> null;
        });
        var serverField = Bukkit.class.getDeclaredField("server");
        serverField.setAccessible(true);
        serverField.set(null, server); // avoid server build-info discovery in standalone JVM
        try (ZipFile zip = new ZipFile(args[0])) {
            PluginDescriptionFile desc = new PluginDescriptionFile(zip.getInputStream(zip.getEntry("plugin.yml")));
            for (Permission permission : desc.getPermissions()) manager.addPermission(permission);
        }
        try (InputStream input = new FileInputStream(args[1])) {
            Map<?,?> data = new Yaml().load(input);
            for (Permission permission : Permission.loadPermissions(data, "Invalid QoL permission", Permission.DEFAULT_PERMISSION)) manager.addPermission(permission);
        }
        PermissibleBase player = new PermissibleBase(null); // non-OP
        for (String name : List.of("chestsort.use", "GSit.Sit", "GSit.SitClick", "GSit.SitToggle", "GSit.Lay")) check(player,name,true);
        for (String name : List.of("chestsort.admin", "GSit.Crawl", "GSit.CrawlSneak", "GSit.CrawlToggle", "GSit.PlayerSit", "GSit.PlayerSitToggle", "GSit.Spin", "GSit.LegsUp", "GSit.BellyFlop", "GSit.Reload")) check(player,name,false);
        System.out.println("PERMISSIONS_OK non-OP; 15 assertions passed");
    }
    static void check(PermissibleBase player, String name, boolean expected) {
        boolean actual = player.hasPermission(name);
        if (actual != expected) throw new AssertionError(name+" expected="+expected+" actual="+actual);
        System.out.println(name+"="+actual);
    }
}
