<?php
/**
 * Plugin Name: NextTamil Bridge
 * Description: Lets the NextTamil posting agent save Rank Math SEO fields (focus keyword, meta description) through the REST API.
 * Version: 1.0.0
 * Author: Next Tamil
 */
if (!defined('ABSPATH')) exit;

function nxbr_register_meta() {
    foreach (['rank_math_focus_keyword', 'rank_math_description', 'rank_math_title'] as $key) {
        register_post_meta('post', $key, [
            'type'          => 'string',
            'single'        => true,
            'show_in_rest'  => true,
            'auth_callback' => function () { return current_user_can('edit_posts'); },
        ]);
    }
}
add_action('init', 'nxbr_register_meta');
