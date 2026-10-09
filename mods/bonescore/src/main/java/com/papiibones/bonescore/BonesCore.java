package com.papiibones.bonescore;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.minecraft.item.Item;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class BonesCore implements ModInitializer {
    public static final String MOD_ID = "bonescore";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    public static final Item BONE_WAND = Registry.register(
            Registries.ITEM,
            Identifier.of(MOD_ID, "bone_wand"),
            new Item(new Item.Settings().maxCount(1)));

    @Override
    public void onInitialize() {
        ServerPlayConnectionEvents.JOIN.register((handler, sender, server) ->
                handler.player.sendMessage(Text.literal("Welcome to the pack, " + handler.player.getName().getString() + "!"), false));
        ServerLifecycleEvents.SERVER_STARTED.register(server -> LOGGER.info("Bones Core loaded"));
    }
}
